# Third-party notices

## Music

**"Lofi Vinyl Teapot"** by **ornave**
Source: [Pixabay Music](https://pixabay.com/music/lofi-lofi-vinyl-teapot-553356/)
License: [Pixabay Content License](https://pixabay.com/service/license-summary/)

The track is included only as background music for the game, saved as `music.mp3`. It is not covered by this project's MIT license. If you reuse or redistribute this project, please check the Pixabay license terms for the track, or replace `music.mp3` with your own.

The bell chime is not a recording. The game makes it with numpy when it starts.

## Libraries

Installed separately through `requirements.txt` and not bundled with this repository:
- **[pygame](https://www.pygame.org/)**: LGPL 2.1
- **[NumPy](https://numpy.org/)**: BSD 3-Clause
- **[pandas](https://pandas.pydata.org/)**: BSD 3-Clause
- **[Matplotlib](https://matplotlib.org/)**: Matplotlib License (PSF-based)

## Fonts

The game uses **Georgia** through `pygame.font.SysFont`, which loads it from your system. No font files are included. If Georgia isn't installed, pygame falls back to a default font.
