# Disappearing Text Writing App

A tiny desktop toy: type into a text box and watch it dissolve. A ring drains and
the text color fades toward the background over a countdown that resets on every
keystroke; stop typing and the box clears itself once the ring runs out.

## Why it exists

A small tkinter exercise built to practice event binding and timed callbacks in a
GUI event loop, specifically `after()`-driven animation loops tied to user input,
and to turn an invisible timer into something the user can actually watch happen.

## Features

- Dark-themed window: a bordered card holds the text box, a countdown ring, a
  status label, and a live character counter, all on a consistent dark palette
  instead of the bare default widgets.
- Countdown ring: a circular arc above the text box drains clockwise over the
  configured fade duration and shifts color from blue to red as time runs low, so
  the impending clear is visible before it happens, not a surprise.
- Fading text: the text color itself is interpolated frame by frame from full
  brightness toward the text box's own background color over the same countdown,
  so the words visually dissolve rather than snapping to blank.
- Status label that reads "Idle", "Typing...", "Fading..." (once the ring drops
  below 30%), or "Cleared", plus a running character count.
- Reset button that clears the box and returns everything to the idle state
  immediately.
- Fade duration is adjustable at runtime with +/- buttons, from 2 to 15 seconds,
  shown as "Fade: Ns".
- Typing any letter, digit, or punctuation symbol resets the countdown; the ring
  and text snap back to full brightness on every keystroke, so continuous typing
  keeps the text fully visible.

## Architecture

One file, `main.py`, built around a single `DisappearingTextApp` class:

- `_build_ui()` builds the window: a title, a bordered card `Frame`, the countdown
  ring (`tk.Canvas`), the `Text` widget, and a controls row (Reset button, +/-
  timeout buttons).
- `_on_key(event)` is bound to `<Key>` on the text widget. It only reacts to
  `event.char.isprintable()` keys, so arrows, backspace, and modifiers don't reset
  the timer (backspace still edits the text normally through tkinter's default
  handling). On a qualifying keystroke it stamps `self.last_activity = time.time()`
  and immediately restores the text to full brightness.
- `_tick()` is a self-rescheduling loop (`root.after(TICK_MS, self._tick)`, 40ms
  step) that runs for the life of the app rather than a one-shot timer. Each tick
  it computes `remaining = timeout_seconds - elapsed_since_last_activity`, redraws
  the ring at that fraction via `_draw_ring()`, and recolors the text with
  `lerp_color()`. When `remaining <= 0` it clears the text box and resets state.
- `lerp_color(c1, c2, t)` linearly interpolates two hex colors channel by channel;
  it drives both the text fade and the ring's blue-to-red color shift.
- `_draw_ring(fraction, color)` redraws the canvas each tick: a dim full-circle
  track plus a `create_arc(..., style="arc")` foreground arc whose extent is
  `-360 * fraction`, giving the draining-clockwise look.
- Timeout is a plain instance attribute (`self.timeout_seconds`) changed by the
  +/- buttons; the running countdown reads it fresh every tick, so changing it
  mid-countdown adjusts the remaining time proportionally rather than requiring a
  restart.

## Setup

Requires Python 3 with tkinter available (bundled with most Python installs; on
Debian/Ubuntu run `sudo apt-get install python3-tk` if it's missing).

```bash
pip install -r requirements.txt  # no-op: stdlib only
```

## Usage

```bash
python3 main.py
```

Type in the box. Watch the ring above it drain and the text dim as you go quiet;
stop typing long enough and both the ring and text bottom out, and the box clears.
Use the +/- buttons to change how long the fade takes (2-15 seconds), and Reset to
clear and start over immediately.

## Challenges

- **Debounce vs. fixed timer**: the natural first instinct is a single fixed timer
  from when typing starts. The actual behavior needed is a timer that resets on
  every keystroke, so the box only clears after N seconds of *inactivity*. Rather
  than cancel/reschedule a one-shot `after()` on every keypress, the rewrite uses a
  continuous animation loop that reads `time.time() - last_activity` each tick;
  a keystroke just updates `last_activity`, no cancellation bookkeeping needed.
- **Making an invisible timer visible**: the original version had a countdown
  ticking with nothing shown for it, so the text would vanish with no warning. The
  ring and the color fade are both driven off the same `remaining` fraction each
  tick, so they always agree with each other and with when the clear actually fires.
- **Filtering which keys count**: `<Key>` fires for every key, including Shift,
  Ctrl, arrow keys, and Backspace. Without filtering, pressing an arrow key would
  reset the fade timer even though no visible text changed. `event.char.isprintable()`
  gates the reset logic to actual printable input in one check instead of four
  hand-written character lists.
- **Redrawing the ring without flicker**: `Canvas.delete("all")` followed by
  redrawing the track and arc every tick at 40ms is cheap enough on a canvas this
  small (64x64) that there's no visible flicker, so no double-buffering was needed.
- **A leftover variable name broke the ring diagram's LaTeX build.** The ring
  diagram in `docs/explainers/deep-dive.pdf` initially tried to draw the
  background track with `\draw[ACCENT_DIM, ...]`, treating the Python constant
  name `ACCENT_DIM` as if it were also a valid TikZ color, which it isn't (TikZ
  never saw that identifier defined anywhere and the underscore isn't legal in
  plain text mode either). `pdflatex` failed outright until the stray token was
  dropped in favor of a plain `gray!40` for the track color.

## What I learned

- `tk.Text.delete("1.0", "end")` is the idiom for clearing a text widget; positions
  in tkinter's Text widget use `"line.column"` strings, not plain integers.
- A self-rescheduling `root.after(ms, self._tick)` loop is a simple way to drive a
  continuous animation (ring + fade) without a separate threading or event-based
  animation library; the loop just reads current state each pass instead of trying
  to schedule and cancel one-shot timers for every visual change.
- `Canvas.create_arc(..., style="arc")` with a negative `extent` draws a clockwise
  arc from the `start` angle, which is what makes the ring look like it is
  draining rather than filling.
- Linear interpolation between two hex colors (`lerp_color`) is enough to fake a
  smooth fade; no color library or extra dependency is needed for a two-color
  gradient.

## What I'd do differently

- The ring and text fade both use a linear interpolation, so the color change
  reads a bit uniform; an eased curve (fast at first, slowing near zero) would
  look more natural.
- Changing the fade duration mid-countdown rescales the remaining time
  proportionally rather than restarting cleanly at the new duration; that is a
  reasonable default but worth flagging since it means the ring can jump slightly
  when you press +/- while it is draining.
- A tiny sound or window flash right at the clear moment would reinforce the
  visual cue for anyone not looking directly at the ring.
