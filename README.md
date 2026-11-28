# Beki Farm website preview

Static corporate website, deployed from `main` to GitHub Pages by `.github/workflows/pages.yml`. There is no production build step. All existing internal pages and six supplied illustrations are retained. Preliminary review notices and `noindex,nofollow` remain in place.

## Cinematic homepage

`assets/cinematic.js` uses native scroll events, `requestAnimationFrame`, and paused H.264 video seeking. It never calls `play()`. A single seek finishes before another is requested. Animation work stops when settled, outside the section, or in a hidden tab.

The selected MP4 is fetched once as a browser Blob before motion starts. All seeks then use buffered local bytes, avoiding network byte-range latency during scrolling. The object URL is released when the static fallback is activated. The film adds at most 7.79 MB of compressed media on desktop or 3.36 MB on mobile, excluding the browser's decoder buffers.

The hero occupies 400svh on desktop, 320svh on tablets, and 270svh on phones. Its viewport pins behind the homepage navigation, then releases into the original homepage content. The four scenes cover 0–25%, 25–50%, 50–75%, and 75–100% of the scroll range. The narrow-screen crop follows the farmer, then the close-up hen.

Visitors can skip the introduction or jump between scenes using the four keyboard-accessible markers. Static presentation keeps the headline, story summary, product and grower links available with JavaScript disabled, reduced motion, data saving, very slow connections, short landscape screens, media errors, slow loading, or unsupported seeking.

## Media

| Asset | Dimensions | Size |
|---|---|---:|
| Supplied Google Flow source | 1920 × 1080 | 12,491,480 bytes |
| `assets/videos/farm-cinematic.mp4` | 1600 × 900 | 7,787,569 bytes |
| `assets/videos/farm-cinematic-mobile.mp4` | 960 × 540 | 3,355,045 bytes |
| `assets/images/cinematic-poster.webp` | 1600 × 900 | 130,326 bytes |

The 190 video frames are retained at 24fps. Both MP4 variants use H.264, YUV420P, no B-frames, a keyframe every six frames (0.25 seconds), no audio, and `moov` before `mdat` for fast start. Each visitor loads only one video variant; static modes do not request either video.

The film, poster, and six original images are AI-generated illustrations. They do not depict verified Beki Farm facilities, products, employees, or events. See `photo-credits.html` for the public disclosure.

## Validation

Run `python tests/check_cinematic.py` with Python Playwright and its Chromium browser installed. The script serves the site below the GitHub Pages subdirectory and supports byte-range media requests.

The suite checks six viewport widths (375, 390, 768, 1024, 1440, 1920), five forward positions and four reverse positions per width, stopping at rest, no autoplay, scene timing, progress, primary navigation, skip focus, responsive menus, five static fallback cases, and all seven HTML pages at each width. Results and PNG screenshots go into ignored `test-results/`.

The local Chromium suite passed 54 forward/reverse checks and 42 page/viewport regression checks. At rest it observed no continuing video progress and no ongoing animation loop. Local layout-shift observations were zero at 375, 390, and 1440 pixels. These local timing observations are not a simulated slow-network performance score.

`python tests/check_loading.py` adds an eight-second cold media-response test. The poster, menu, scene text, final CTA, and skip option remain usable during loading, and the video recovers into forward/reverse seeking once available. A cold-load allowance of 20 seconds avoids discarding a valid first request prematurely; a media error or unsuccessful seek still returns to the static presentation.

An optional WebKit check reports whether its compatible browser is installed. The available WebKit binary and installed driver use different protocol versions, so Safari-engine and physical iPhone/Android testing could not be completed in this environment. Do not treat Chromium mobile emulation as physical device certification.

See [desktop and mobile storyboard screenshots](docs/cinematic-review.jpg). The existing deployment workflow copies the complete `assets/` directory, including both videos and their supporting CSS, JavaScript, and poster.

The homepage opens with transparent navigation over the film and fades to a white header when the cinematic scroll sequence finishes. The existing Beki Farm rooster mark is used in each main navigation, with a circular CSS mask removing the exterior white square without changing the emblem. Media disclosure and preliminary review information remain on the credits page; noindex is retained.

## Editorial interface refinements

Headings, images, navigation and actions share a responsive content grid. Primary buttons use harvest gold; secondary actions use an outline. Product headings link to their relevant category or grower program, and the contact panel uses a deep green background. The homepage introduction and company journey use balanced text and photography, with less unused space.

The cinematic controls show a synchronized `01 / 04` chapter counter, one progress bar, and four 44-pixel scene targets with labels on hover or keyboard focus. The scroll cue fades after the visitor starts scrolling. Only the final chapter reveals the product and grower buttons; their space remains reserved to keep the text position stable. Static modes expose both actions immediately. The visible skip link is hidden until keyboard focus.

The five grower stages are semantic ordered lists: a connected horizontal sequence on desktop and a numbered vertical sequence on smaller screens. Run `python tests/check_refinements.py` to verify chapter counters, CTA timing, clear space around text and controls, the header transition, and process layouts at all six widths.
