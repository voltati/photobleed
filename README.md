<img src="assets/icon.svg" width="64" height="64" alt="">

# Photobleed

Photobleed is a native Linux image editor and command-line tool written in [Blood](https://github.com/anomalyco/blood). The desktop and the command line share the same layer compositor, editing engine and file codecs. GTK 3 handles windows, input and dialogs. Cairo and Pango draw the desktop and rasterize text. Photobleed runs without PhotoCraft, Rust, a browser or another editor.

This is a partial port of [PhotoCraft main at 0766dece](https://github.com/storytold/photocraft/tree/0766dece52dc6cc62ffd9a490051f65dd1bbe72a). The workspace reports version 0.24.6. The published v0.24.6 binary used to generate comparison files differs from that revision, including its Vibrance calculation.

## Build and launch

The tested target is x86-64 Linux. Install Blood 0.0.25, Zig 0.15.2 and the GTK 3, GDK, Cairo, Pango, GdkPixbuf, GLib, GIO, WebP and libdeflate libraries. On Debian or Ubuntu the development packages include `libgtk-3-dev`, `libwebp-dev` and `libdeflate-dev`. Use a desktop font and the PNG and JPEG loaders for GdkPixbuf.

```sh
scripts/blood.sh pkg fetch
scripts/blood.sh
build/photobleed
build/photobleed photo.png
```

The build script checks `~/.blood/bin`, `~/.blood/zig-0.15.2/ziglang` and the current search path. It uses Zig as the C linker driver and creates local library links in `build/lib` when `ldconfig` is available. You can set `BLOOD_CC` to another compatible driver. The lockfile pins Blood's ZIP and XML packages. Only the desktop needs a display.

Keep `build/photobleed` and `build/photobleed-desktop` together in the same trusted directory. The first runs all command-line jobs itself. For a graphical session it uses Linux's `/proc/self/exe` to find the native desktop program beside it, even when you start through a symlink. Use `build/photobleed -- FILE` for names that begin with a dash or match a command. If you copy only `photobleed`, commands still work and the desktop reports the missing program. You can also launch `build/photobleed-desktop` directly. The default build with the supplied Zig driver avoids loading GTK, GDK, Cairo and Pango for command-line jobs.

For command-line use alone, run `scripts/blood.sh cli` with the supplied Zig driver. It builds `build/photobleed-cli` without GTK, GDK, Cairo or Pango. It still uses GdkPixbuf, GLib, GIO, GObject, WebP and libdeflate. `photobleed-cli` and `photobleed` run the same commands and use the same file formats.

## Edit an image

Launch without arguments for a 960 × 640 white background and a transparent drawing layer. Drag with the blue brush, click a color swatch or open the foreground color dialog. The options bar changes with the active tool. The status bar shows tool hints and document coordinates.

| Task | Controls |
| --- | --- |
| New, open, place as a layer | Ctrl+N, Ctrl+O, Ctrl+Shift+O |
| Save project, save as, export | Ctrl+S, Ctrl+Shift+S, Ctrl+Shift+E |
| Undo and redo | Ctrl+Z and Ctrl+Shift+Z. Click a step in History to return to it. |
| Brush and eraser | B and E. Use the bracket keys for size and number keys for opacity. Alt-click to sample. |
| Color | I samples the composite. X swaps colors and D resets them. Right-click a swatch to choose the background. |
| Fill and gradient | G and Shift+G. Choose linear or radial in the options bar. |
| Select | M for rectangle, Shift+M for ellipse, L for lasso and W for wand. Shift adds, Alt subtracts and both intersect. Ctrl+D deselects. |
| Move and crop | V drags the active layer or selected pixels. Arrow keys nudge. C crops on release. Esc cancels a drag. |
| Shapes and text | U draws a rectangle, O an ellipse, Shift+U a line. Hold Shift to constrain. T places raster text on a new layer. |
| Layers | Ctrl+Shift+N creates a layer. Ctrl+J duplicates it. F2 renames it. Ctrl+E merges down. |
| Zoom and pan | Scroll over the image to zoom around the pointer. Hold Space and drag to pan. Ctrl+0 fits, Ctrl+1 shows actual pixels. |

The Layers panel controls visibility, locks, blend mode, opacity and order. The Layer menu also creates groups, clipping masks and adjustment layers. **Replace adjustment** changes an adjustment layer while keeping its name, mask and stack position. Use **Image** for dimensions, canvas rotation and direct color adjustments. **Filter** includes blur, median, sharpening, high pass, noise, mosaic, edge detection and emboss.

Ctrl+J creates an independent layer. The two layers initially share the pixel buffer, while each gets its own mask immediately. Moving or hiding a duplicate does not copy its pixels. Invert on a new duplicate writes the result to a separate buffer. Painting can require a full copy first. Changing or deleting the original can also copy its pixels for the remaining duplicates. The first edit and Undo on a duplicate can redraw the full canvas. Saved files contain the pixels of each layer.

Click a mask badge to target the mask. Brush and Eraser edit the mask. Choose **Mask > Paint pixels** before using pixel edits such as Fill, Cut, Gradient or Invert. Moving a layer carries its mask beyond the canvas edge. A transform or flip with a selection affects the selected pixels and the corresponding part of the mask. The Reveal All and Hide All commands replace the layer mask and keep the selection.

A new opaque canvas has a protected Background at the bottom of the stack. Click its lock to convert it to a movable layer. On the Background, Cut, Clear, Eraser and moving selected pixels fill the exposed area with the background swatch. Extending the canvas uses the same color. The command line uses white. Adding a mask or transforming the entire Background turns it into an ordinary layer. A new transparent canvas starts with an ordinary layer named Layer 1. You cannot delete the last layer.

## Saving and interchange

**Use `.pbleed` for ongoing edits.** It keeps the document size and resolution, active layer, layer stack, masks, groups, clipping, supported adjustments and selection. Version 3 stores the Background flag, the mask default and mask pixels outside the canvas. It uses JSON records, raw or Zstandard-compressed planes and a checksum. The reader accepts versions 1 and 2. Those versions have ordinary layers and infer the mask default from the top left pixel. History and clipboard data stay in memory. Undo keeps at most 100 steps and budgets 768 MiB for replaced pixel data. It retains the newest step even if that step exceeds the budget.

PNG export can borrow the pixels of a single opaque layer that exactly matches the canvas. A protected Background on this path produces an RGB PNG that reopens as a Background. An ordinary layer retains its alpha channel and reopens as Layer 0. Changing the number of available CPUs can change the compressed bytes and file size without changing the pixels.

The desktop prompts before discarding changes. Save on an imported file asks for a new filename. The desktop requires a new path for PSD, ORA and PCraft copies. It asks before replacing an existing Photobleed project or flat export. Saving an interchange copy or exporting a flat image leaves unsaved project edits marked. Keep the originals and check any import warnings.

| Format | Scope |
| --- | --- |
| PNG, JPEG, WebP | Still images. Export writes the visible composite and omits layers and metadata. JPEG has no transparency. |
| PhotoCraft `.pcraft` | Version 1 archives with 8-bit RGB pixels, masks, selections, groups and supported adjustment layers. The reader checks tile data and reports dropped properties. Layer masks can extend past the canvas. Selections stop at the edge. |
| Photoshop `.psd` | 8-bit RGB documents with supported pixel layers, blend modes and basic masks. Reads raw, RLE, ZIP and ZIP Prediction data and writes RLE. Advanced blending or unsupported blocks can prevent import. The writer keeps mask offsets and refuses mask rectangles that exceed its size limit. Export excludes groups and adjustment layers. No PSB. |
| OpenRaster `.ora` | PNG layers, offsets, opacity, supported blends and nested groups. Desktop Save refuses masks, separate fill opacity and selections. Explicit command-line export can bake enabled pixel masks into the image. Adjustment layers and clipping are unsupported. |

## Command line

Use `build/photobleed --help` for syntax and `build/photobleed commands --json` for the supported command IDs and parameter names. The following example makes a two-layer project and renders it to PNG.

```sh
pb=build/photobleed
"$pb" run --new '{"width":306,"height":117,"background":"#284578"}' \
  --cmd layer.new.layer --params '{"name":"Warm rectangle","opacity":0.65,"mode":"Screen"}' \
  --cmd select.rect --params '{"x":14,"y":12,"width":258,"height":69}' \
  --cmd edit.fill --params '{"color":"#ff513c"}' \
  --cmd select.deselect --out scene.pbleed
"$pb" info scene.pbleed
"$pb" convert scene.pbleed scene.png
"$pb" run scene.png --cmd document.pixel --params '{"x":20,"y":30}'
```

`run` prints one JSON result per command. If a `run` or `batch` job contains no Undo or Redo, Photobleed releases each command's undo data when the command finishes. When no selection is active, Photobleed can combine consecutive channel adjustments into one pass over the pixels. It rounds to 8 bits after each adjustment. Any command that reads the result or changes the layer ends the sequence. Desktop and `serve` sessions retain their history.

Use a new destination when converting files. Replacing the input requires `--in-place`. The command line refuses to overwrite an imported layered document or replace a native project with a flat export.

For a batch, put the input files in `photos` and use a separate output directory. Recursive scans skip the output directory. Batch skips recorded save, export and view commands and uses the output options below. Action files can also contain named actions selected with `--action NAME`.

```sh
printf '%s\n' '[{"command":"image.adjustments.invert"}]' > invert.json
build/photobleed batch --actions invert.json --in photos --out negatives \
  --recursive --format png --naming '{name}-{serial:2}.{ext}'
```

`serve` reads one JSON request per line on standard input and replies on standard output. The session ends at EOF. Use `methods` to discover the supported subset of PhotoCraft's control protocol.

```sh
build/photobleed serve <<'REQUESTS'
{"id":1,"method":"doc.new","params":{"width":128,"height":100}}
{"id":2,"method":"engine.execute","params":{"command":"edit.fill","params":{"color":"#125090"}}}
{"id":3,"method":"doc.inspect"}
REQUESTS
```

File access in `serve` requires `--automation-read-root DIR` or `--automation-write-root DIR`. Requests name a file directly inside the granted directory. The service refuses links, nested paths and overwrites. It limits files to 128 MiB. The protocol runs synchronously over local pipes.

## Differences from PhotoCraft

- The desktop edits one document at a time with CPU rendering. Large filters and saves can block input. There is no autosave or crash recovery.
- Editing uses 8-bit RGB with alpha. Photobleed does not preserve color profiles, EXIF or all application metadata. It has no high-bit-depth, CMYK, RAW or color-managed workflow.
- The fast PNG reader for plain RGB and RGBA files checks the zlib checksum and exact payload length. It rejects trailing compressed data or extra rows that some readers ignore. PNGs with color profiles, palettes or interlacing use GdkPixbuf.
- Shapes and text become pixels. There are no editable type or vector layers, smart objects, layer styles, timeline, GPU preview or plugin host.
- Photobleed uses PhotoCraft's legacy Vibrance method for direct adjustments and new adjustment layers. At the pinned revision, PhotoCraft defaults to the newer method for new layers. Photobleed refuses files that need its measured tables or a temperature or tint change.
- The desktop exposes part of the engine. Adjustments and filters use numeric dialogs without live previews. Brush input uses constant pressure. Gradients have two stops. Expect some pixel differences at the edges of rotated layers, ellipses and scaled selections, in radial gradients and at brush stroke endpoints.
- The command registry and control protocol cover a subset of upstream commands and options. There is no network listener, background job system or nested batch. The project does not ship macOS, Windows or web builds.

## Tests

```sh
scripts/blood.sh check
scripts/blood.sh test --engine native
scripts/blood.sh
python3 scripts/commands.py
python3 scripts/smoke.py
```

The command test checks for 103 unique command IDs. It runs each on a fresh 23 × 19 canvas with the necessary setup, then checks the response and PNG structure. These checks cover dispatch and rendering. They do not compare every command's pixels or test every parameter.

The graphical test starts its own Xvfb server and uses Python 3, libX11 and libXtst. Set `XVFB` to a custom Xvfb path if needed. The test checks missing and mislinked desktop programs, starts through a symlink, reopens a file with spaces and a leading dash, paints, undoes, redoes, toggles a layer, draws a rectangle, uses the Image menu, cancels a close with unsaved edits, saves through GTK, reopens the project and checks an exported PNG pixel. Set `SMOKE_CAPTURE=build/screens` to save screenshots with ImageMagick.

## CPU benchmarks

![On a 1080p PNG, Photobleed ran Invert 1.96 times as fast as PhotoCraft, brightness and rotation 3.50 times as fast, and nine adjustments 3.20 times as fast.](benchmarks/photobleed-vs-photocraft.png)

The table compares the default Photobleed executable with the published PhotoCraft 0.24.6 CLI. Each job starts a process, opens a 1920 × 1080 PNG, edits it and saves a PNG. With both programs restricted to one logical CPU, Photobleed ran these jobs 5.16 to 9.40 times as fast. Photobleed's default PNG exports of the two unedited images were 5.2% and 16.2% larger.

At default settings both programs took about 6.4 ms to print help. PhotoCraft printed help slightly sooner in the seven rounds on one CPU and in the second image run. In a running session on the generated texture, Photobleed duplicated a layer in 0.027 ms and PhotoCraft took 0.058 ms. Undo and Redo took under 0.15 ms at the median for both programs. In the standalone CLI run, PhotoCraft took 0.040 ms for Redo and Photobleed took 0.093 ms. These times include communication over pipes and vary with scheduling. The [history tests](benchmarks/README.md#warm-history-and-editing-a-duplicate) measure repeated requests and the first edit on a duplicate. These results cover CPU commands on one machine. We did not measure desktop responsiveness or other formats.

See the [measured results and raw samples](benchmarks/README.md) for all operations, ranges and pixel checks. A [separate CPU diagnostic](benchmarks/README.md#cpu-use-during-a-fresh-invert-job) compares default settings, thread environment limits and CPU affinity.

Use Python 3.10 or later with Pillow 9.1 or later and a local PhotoCraft 0.24.6 CLI. Build Photobleed first. Run on an idle Linux machine with enough space for temporary PNGs. Both editors run without a display or GPU.

```sh
python3 scripts/benchmark.py --photocraft /path/to/photocraft-cli --stock --report build/stock.json
python3 scripts/benchmark.py --photocraft /path/to/photocraft-cli --cpu 2 --report build/single.json
python3 scripts/benchmark.py --photocraft /path/to/photocraft-cli --history --stock --report build/history-stock.json
python3 scripts/benchmark.py --photocraft /path/to/photocraft-cli --history --cpu 2 --report build/history-single.json
```

By default both programs use the first available logical CPU, one thread and the same generated 1920 × 1080 RGB texture. Use `--cpu 2` to choose the CPU, `--stock` to inherit the available CPUs and runtime thread defaults, or `--input photo.png` to test an existing PNG. Use `--photobleed PATH` to compare another build. Select distinct report paths for separate runs.

With `--stock`, both programs can use multiple CPUs. Photobleed runs the pixel edits on one thread with SIMD instructions. Its PNG encoder checks the process's CPU affinity and can use up to eight threads for 1 to 32 MiB of filtered data. Setting `BLOOD_THREADS` alone does not limit those workers. Restricting the process to one logical CPU selects serial compression. The default benchmark runs `build/photobleed`.

The script validates outputs, warms both programs once, then alternates their order for seven rounds. The JSON report includes the binary and input hashes, CPU, temporary filesystem, commands, parameters, raw samples in milliseconds, PNG sizes, validation results, ranges and medians. A ratio above 1 means Photobleed took less time. Read each workload separately.

- `serve` measures a request and its reply in a persistent process. Each edit starts on the same image. The script undoes each edit before the next one and times Undo and Redo after Invert. It checks the redo against the original inversion. Export saves the restored image to disk.
- `cli.help` starts a process, prints help and exits. The other `cli` cases include process startup, decoding, edits and PNG export. They use fresh processes and warm filesystem caches.
- The script compares decoded RGBA channels outside the timed runs. It requires exact equality except for the radius 3 Gaussian blur, which allows one level per 8-bit channel for rounding. It checks restored pixels against the input and verifies that duplication creates a second layer. A failed comparison invalidates the affected measurement.

The separate `--history` run measures Duplicate followed by Invert on the new layer. It checks the layer count and decoded pixels for every pair. It also measures 2,000 cycles of Undo, Redo and Inspect after a warmup. These requests include the time for both processes to exchange a message over pipes.

## License

PhotoCraft is copyright 2026 ArtCraft Team and the PhotoCraft contributors. Photobleed retains the choice of [MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE). See [NOTICE](NOTICE) for attribution and the source revision. The blue P is the original Photobleed project icon.
