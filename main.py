import time
import tkinter as tk

# Disappearing text writing app
#
# Type into the box. Every printable keystroke resets a countdown. The ring
# and the text color both drain toward the background over that countdown;
# when it hits zero the box clears itself. Stop typing to watch it happen.

BG = "#1a1b26"          # window background
CARD_BG = "#20222f"     # card behind the text box
TEXT_BG = "#1f2335"     # text box background
TEXT_FG = "#c0caf5"     # normal (fully visible) text color
MUTED_FG = "#565f89"    # dim labels
ACCENT = "#7aa2f7"      # ring color, title accent
ACCENT_DIM = "#3b4261"  # ring track (the "empty" part)
DANGER = "#f7768e"      # ring color when time is almost up

TICK_MS = 40            # animation step
MIN_TIMEOUT = 2
MAX_TIMEOUT = 15
DEFAULT_TIMEOUT = 5

RING_SIZE = 64
RING_WIDTH = 6


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % rgb


def lerp_color(c1, c2, t):
    """t=0 -> c1, t=1 -> c2"""
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex((
        round(r1 + (r2 - r1) * t),
        round(g1 + (g2 - g1) * t),
        round(b1 + (b2 - b1) * t),
    ))


class DisappearingTextApp:
    def __init__(self, root):
        self.root = root
        self.timeout_seconds = DEFAULT_TIMEOUT
        self.last_activity = None   # time.time() of last qualifying keystroke, None = idle
        self.was_cleared = False

        self._build_ui()
        self._tick()  # start the animation loop; runs for the app's lifetime

    # ---------- UI ----------

    def _build_ui(self):
        root = self.root
        root.config(bg=BG)
        root.title("Disappearing Text Writing App")
        root.geometry("640x520")
        root.resizable(False, False)

        title = tk.Label(
            root, text="Disappearing Text", font=("Helvetica", 22, "bold"),
            bg=BG, fg=TEXT_FG,
        )
        title.pack(pady=(24, 2))

        subtitle = tk.Label(
            root, text="Stop typing and watch it fade away.",
            font=("Helvetica", 11), bg=BG, fg=MUTED_FG,
        )
        subtitle.pack(pady=(0, 16))

        # Card frame holding the ring + text box, gives a bordered look
        # instead of a bare Text widget floating on the window background.
        card = tk.Frame(root, bg=CARD_BG, highlightbackground=ACCENT_DIM,
                         highlightthickness=1, bd=0)
        card.pack(padx=24, pady=0, fill="both", expand=True)

        top_row = tk.Frame(card, bg=CARD_BG)
        top_row.pack(fill="x", padx=16, pady=(16, 8))

        self.status_label = tk.Label(
            top_row, text="Idle", font=("Helvetica", 11, "bold"),
            bg=CARD_BG, fg=MUTED_FG,
        )
        self.status_label.pack(side="left")

        self.char_count_label = tk.Label(
            top_row, text="0 chars", font=("Helvetica", 10),
            bg=CARD_BG, fg=MUTED_FG,
        )
        self.char_count_label.pack(side="right")

        # Countdown ring, drawn as an arc that drains clockwise.
        self.ring_canvas = tk.Canvas(
            card, width=RING_SIZE, height=RING_SIZE, bg=CARD_BG,
            highlightthickness=0,
        )
        self.ring_canvas.pack(pady=(0, 8))
        self._draw_ring(1.0, ACCENT_DIM)

        self.text_box = tk.Text(
            card, width=48, height=10, font=("Consolas", 13),
            bg=TEXT_BG, fg=TEXT_FG, insertbackground=TEXT_FG,
            relief="flat", padx=14, pady=12, wrap="word",
            highlightbackground=ACCENT_DIM, highlightthickness=1,
        )
        self.text_box.pack(padx=16, pady=(0, 12), fill="both", expand=True)
        self.text_box.bind("<Key>", self._on_key)

        # Controls: reset button + timeout adjustment
        controls = tk.Frame(card, bg=CARD_BG)
        controls.pack(fill="x", padx=16, pady=(0, 16))

        reset_btn = tk.Button(
            controls, text="Reset", font=("Helvetica", 10, "bold"),
            bg=ACCENT_DIM, fg=TEXT_FG, activebackground=ACCENT,
            activeforeground=BG, relief="flat", padx=12, pady=4,
            command=self._reset, cursor="hand2",
        )
        reset_btn.pack(side="left")

        timeout_frame = tk.Frame(controls, bg=CARD_BG)
        timeout_frame.pack(side="right")

        minus_btn = tk.Button(
            timeout_frame, text="-", font=("Helvetica", 11, "bold"),
            bg=ACCENT_DIM, fg=TEXT_FG, activebackground=ACCENT,
            activeforeground=BG, relief="flat", width=2,
            command=self._decrease_timeout, cursor="hand2",
        )
        minus_btn.pack(side="left", padx=(0, 6))

        self.timeout_label = tk.Label(
            timeout_frame, text=self._timeout_text(), font=("Helvetica", 10),
            bg=CARD_BG, fg=MUTED_FG, width=12,
        )
        self.timeout_label.pack(side="left")

        plus_btn = tk.Button(
            timeout_frame, text="+", font=("Helvetica", 11, "bold"),
            bg=ACCENT_DIM, fg=TEXT_FG, activebackground=ACCENT,
            activeforeground=BG, relief="flat", width=2,
            command=self._increase_timeout, cursor="hand2",
        )
        plus_btn.pack(side="left")

    def _timeout_text(self):
        return f"Fade: {self.timeout_seconds}s"

    # ---------- ring drawing ----------

    def _draw_ring(self, fraction, color):
        """fraction in [0,1]: how much of the ring is still 'full'."""
        c = self.ring_canvas
        c.delete("all")
        pad = RING_WIDTH
        bbox = (pad, pad, RING_SIZE - pad, RING_SIZE - pad)
        # background track (always full circle, dim)
        c.create_oval(*bbox, outline=ACCENT_DIM, width=RING_WIDTH)
        # foreground arc, draining clockwise from the top
        extent = -360 * fraction
        if fraction > 0:
            c.create_arc(
                *bbox, start=90, extent=extent, style="arc",
                outline=color, width=RING_WIDTH,
            )

    # ---------- event handling ----------

    def _on_key(self, event):
        if not event.char or not event.char.isprintable():
            return
        self.last_activity = time.time()
        self.was_cleared = False
        self.text_box.config(fg=TEXT_FG)
        self.status_label.config(text="Typing...", fg=ACCENT)

    def _reset(self):
        self.text_box.delete("1.0", "end")
        self.text_box.config(fg=TEXT_FG)
        self.last_activity = None
        self.was_cleared = False
        self.status_label.config(text="Idle", fg=MUTED_FG)
        self._draw_ring(1.0, ACCENT_DIM)

    def _decrease_timeout(self):
        self.timeout_seconds = max(MIN_TIMEOUT, self.timeout_seconds - 1)
        self.timeout_label.config(text=self._timeout_text())

    def _increase_timeout(self):
        self.timeout_seconds = min(MAX_TIMEOUT, self.timeout_seconds + 1)
        self.timeout_label.config(text=self._timeout_text())

    # ---------- animation loop ----------

    def _tick(self):
        char_count = len(self.text_box.get("1.0", "end-1c"))
        self.char_count_label.config(text=f"{char_count} chars")

        if self.last_activity is None:
            # nothing typed yet, or already cleared and idle
            self.root.after(TICK_MS, self._tick)
            return

        elapsed = time.time() - self.last_activity
        remaining = self.timeout_seconds - elapsed
        fraction = remaining / self.timeout_seconds

        if remaining <= 0:
            self.text_box.delete("1.0", "end")
            self.text_box.config(fg=TEXT_FG)
            self.last_activity = None
            self.was_cleared = True
            self.status_label.config(text="Cleared", fg=MUTED_FG)
            self._draw_ring(1.0, ACCENT_DIM)
            self.root.after(TICK_MS, self._tick)
            return

        # ring color shifts from accent to danger as time runs out
        ring_color = lerp_color(ACCENT, DANGER, 1 - fraction)
        self._draw_ring(fraction, ring_color)

        # text fades from full color toward the text box background
        faded_fg = lerp_color(TEXT_FG, TEXT_BG, 1 - fraction)
        self.text_box.config(fg=faded_fg)

        if fraction < 0.3:
            self.status_label.config(text="Fading...", fg=DANGER)
        else:
            self.status_label.config(text="Typing...", fg=ACCENT)

        self.root.after(TICK_MS, self._tick)


if __name__ == "__main__":
    root = tk.Tk()
    app = DisappearingTextApp(root)
    root.mainloop()
