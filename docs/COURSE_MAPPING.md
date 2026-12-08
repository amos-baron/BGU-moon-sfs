# Course mapping

Page numbers = course summary "מבוא לראייה חישובית וביולוגית" (Ofir).

| Code | What it does | Course | Status |
|---|---|---|---|
| `geometry.normals`, `gradients` | gradient space (p, q), surface normal | p.157 | course |
| `reflectance.lambert`, `render` | Lambertian image formation, orthographic camera | p.149–156 (BRDF, Lambert), p.154 (orthographic) | course |
| `reflectance.lommel_seeliger` | lunar-like reflectance | — | NOT course (test of assumptions) |
| `reflectance.cast_shadow_mask` | cast shadows by ray marching | — | NOT course |
| `photometric_stereo.solve` | ≥3 images → normals + albedo | p.157 | course |
| `photometric_stereo` `two_light=True` | 2-image pixels with albedo prior | — | NOT course (extension) |
| `strips.*` (M4) | characteristic strips from singular points | p.158–161 | course (TODO) |
| 2.5D representation (normals before depth) | — | p.139 (Marr) | course |
| `integrate.path_integration` | cumulative sums of slopes | — | NOT course (simple) |
| `integrate.poisson_dct` | least-squares integration via DCT | — (Fourier p.37–50 is the idea behind it) | NOT course |
| `craters.rim_map` | −LoG ridges + non-maximum suppression | p.64–67 | course |
| `craters.hough_circles` | circle Hough transform | p.103–107 | course |
| `metrics.crater_scores` | precision / recall | p.70 | course |
| Gaussian smoothing (strips, rim map) | noise reduction | p.63–65 | course |
| `io.*`, `viz.*`, `prepare_site.py` | PDS/GeoTIFF reading, resampling to a grid, figures | — | plumbing |
