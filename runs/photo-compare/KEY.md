# Upscaling comparison: which column is which

Look at the sheets first, then read this.

- A: Real-ESRGAN on a Modal A10 GPU (today)
- B: plain Lanczos resize, no GPU
- C: Lanczos resize plus a light unsharp mask, no GPU
- D: compact Real-ESRGAN (realesr-general-x4v3) on the session's own CPU, 7.4 s a photo, no Modal

Examples 1-6 are main images after the white-background step; 7-12 are images 2-6. Top row: whole image at Amazon's zoom-pane size. Bottom row: the red square, magnified.
