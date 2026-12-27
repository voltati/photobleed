# Photobleed and PhotoCraft CPU timings

[Download the PNG job summary](photobleed-vs-photocraft.png) or [the full table of 15 measurements](photobleed-vs-photocraft-full.png).

These results compare the optimized Linux binaries with the published PhotoCraft CLI 0.24.6 on an Intel Core 7 240H. They measure two 1920 × 1080 images. They do not measure graphics hardware, desktop latency, memory use, other formats or large layer stacks.

The tables show median wall time in milliseconds, with the minimum and maximum in brackets. The ratio divides PhotoCraft's median by Photobleed's. A ratio above 1 favors Photobleed. Small changes and submillisecond times are sensitive to scheduling. PNG sizes are bytes in the last round, with Photobleed first.

## Method

The script ran one validation pass, one warmup and seven measured rounds for each configuration. It alternated which program ran first. The second image used three measured rounds. Each configuration used two persistent processes on the same host. Both programs used CPU rendering with no display. Unpinned runs allowed all 16 logical CPUs and used each runtime's default thread count. Both programs can use multiple CPUs. Photobleed runs the pixel edits on one thread. Its PNG encoder can use up to eight threads, including the caller. The controlled run restricted both programs to logical CPU 2 and set the thread environment variables to one. This also selects Photobleed's serial PNG encoder. Files were on Btrfs under `$HOME/.cache`. File timings include the programs' own save and synchronization behavior. The JSON reports replace the user's home path with `$HOME`.

The first eleven rows measure requests and replies over pipes with each editor already running. A separate undo restores the input after each edit. Undo and Redo follow Invert. The last four rows include process startup. The help command prints the program's usage. Each of the other three commands reads the input PNG and writes an output PNG. The last job repeats a sequence of three adjustments three times. It applies Levels, Brightness and Contrast, then Invert. The lossless PNG compression settings differ. Photobleed writes RGB for a full, opaque Background. It uses GIO with zlib level 1 for parallel compression and libdeflate level 1 for serial compression. The PNG bytes and file sizes can change with CPU affinity.

The script decoded each operation's result to RGBA in the validation pass. It also checked the exports and job outputs after the last round. All comparisons matched exactly except for rounding in Gaussian blur. Its largest difference was one level in an 8-bit channel. The script checks Undo against the input, Redo against Invert and layer count after Duplicate.

See [the benchmark instructions](../README.md#cpu-benchmarks). Run each case separately with a new report path. The second image has a hash in its report. It is not distributed here. The other cases use the generated texture.

## Combined executable, default CPU settings

Options `--stock`. [Raw samples and validation](stock.json)

| Workload | Photobleed ms | PhotoCraft ms | Ratio | PNG bytes, Photobleed / PhotoCraft |
| --- | ---: | ---: | ---: | ---: |
| Open | 21.98 [14.27, 49.57] | 29.11 [18.74, 44.98] | 1.32 |  |
| Invert | 1.16 [1.11, 2.17] | 12.06 [10.60, 19.34] | 10.42 |  |
| Undo | 0.125 [0.085, 0.239] | 0.061 [0.046, 0.154] | 0.48 |  |
| Redo | 0.130 [0.012, 0.257] | 0.022 [0.016, 0.181] | 0.17 |  |
| Levels | 2.98 [2.15, 6.15] | 17.63 [13.39, 24.69] | 5.92 |  |
| Brightness and contrast | 3.06 [1.95, 5.85] | 15.79 [11.79, 17.10] | 5.15 |  |
| Rotate 90° | 3.19 [1.30, 4.97] | 141.90 [119.66, 203.19] | 44.50 |  |
| Scale to 50% | 7.59 [4.87, 15.23] | 16.91 [14.58, 19.30] | 2.23 |  |
| Duplicate layer | 0.741 [0.662, 1.86] | 0.113 [0.047, 0.195] | 0.15 |  |
| Gaussian blur | 18.09 [10.45, 27.74] | 39.79 [34.01, 48.93] | 2.20 |  |
| Export PNG | 23.01 [17.30, 40.53] | 91.37 [80.63, 108.22] | 3.97 | 2,554,457 / 2,427,637 |
| Start and print help | 12.47 [11.83, 19.99] | 6.61 [4.57, 7.11] | 0.53 |  |
| Invert job | 73.79 [67.64, 138.35] | 174.99 [153.23, 181.42] | 2.37 | 2,553,736 / 2,427,786 |
| Brightness and rotation job | 75.02 [62.47, 93.28] | 279.59 [240.45, 316.04] | 3.73 | 2,862,892 / 2,767,203 |
| Nine adjustments job | 74.32 [61.01, 117.11] | 303.99 [247.08, 497.66] | 4.09 | 3,539,120 / 3,442,485 |

## Combined executable, one CPU

Options `--cpu 2`. [Raw samples and validation](single.json)

| Workload | Photobleed ms | PhotoCraft ms | Ratio | PNG bytes, Photobleed / PhotoCraft |
| --- | ---: | ---: | ---: | ---: |
| Open | 15.87 [15.49, 17.19] | 25.13 [23.07, 28.08] | 1.58 |  |
| Invert | 0.949 [0.761, 0.997] | 56.43 [49.52, 62.30] | 59.44 |  |
| Undo | 0.013 [0.012, 0.014] | 0.042 [0.036, 0.079] | 3.21 |  |
| Redo | 0.005 [0.005, 0.006] | 0.013 [0.012, 0.022] | 2.45 |  |
| Levels | 2.36 [2.26, 2.46] | 83.99 [77.43, 95.80] | 35.58 |  |
| Brightness and contrast | 2.20 [2.02, 2.28] | 63.84 [62.28, 74.42] | 29.07 |  |
| Rotate 90° | 2.47 [1.51, 2.74] | 92.19 [91.06, 107.65] | 37.39 |  |
| Scale to 50% | 5.68 [5.44, 5.94] | 26.37 [25.70, 31.79] | 4.64 |  |
| Duplicate layer | 0.589 [0.546, 0.722] | 0.040 [0.037, 0.047] | 0.07 |  |
| Gaussian blur | 12.78 [11.78, 13.82] | 88.53 [87.11, 104.63] | 6.93 |  |
| Export PNG | 31.71 [29.11, 36.92] | 240.86 [233.14, 490.78] | 7.59 | 2,470,376 / 2,427,637 |
| Start and print help | 7.72 [7.38, 8.07] | 3.14 [2.98, 4.02] | 0.41 |  |
| Invert job | 65.42 [59.93, 81.80] | 343.12 [315.05, 627.10] | 5.24 | 2,470,336 / 2,427,786 |
| Brightness and rotation job | 69.23 [63.50, 70.56] | 391.10 [373.61, 445.21] | 5.65 | 2,797,294 / 2,767,203 |
| Nine adjustments job | 86.89 [83.06, 99.67] | 808.48 [797.29, 913.79] | 9.30 | 3,524,287 / 3,442,485 |

## Command-line executable, default CPU settings

Options `--stock --photobleed build/photobleed-cli`. [Raw samples and validation](headless.json)

| Workload | Photobleed ms | PhotoCraft ms | Ratio | PNG bytes, Photobleed / PhotoCraft |
| --- | ---: | ---: | ---: | ---: |
| Open | 29.78 [14.15, 38.86] | 36.91 [22.31, 41.93] | 1.24 |  |
| Invert | 1.49 [0.974, 2.29] | 14.29 [11.25, 16.56] | 9.58 |  |
| Undo | 0.135 [0.017, 0.241] | 0.085 [0.043, 0.180] | 0.63 |  |
| Redo | 0.070 [0.008, 0.146] | 0.035 [0.013, 0.163] | 0.50 |  |
| Levels | 4.20 [2.01, 7.47] | 20.79 [15.74, 26.37] | 4.95 |  |
| Brightness and contrast | 3.98 [1.95, 6.94] | 15.55 [13.13, 17.79] | 3.90 |  |
| Rotate 90° | 4.17 [1.44, 5.65] | 165.01 [132.02, 209.63] | 39.57 |  |
| Scale to 50% | 10.30 [4.58, 18.22] | 16.46 [15.32, 23.98] | 1.60 |  |
| Duplicate layer | 0.961 [0.552, 1.59] | 0.102 [0.053, 0.225] | 0.11 |  |
| Gaussian blur | 22.00 [9.92, 35.20] | 40.60 [37.02, 55.95] | 1.85 |  |
| Export PNG | 29.22 [18.95, 52.96] | 88.19 [83.82, 118.07] | 3.02 | 2,554,457 / 2,427,637 |
| Start and print help | 5.90 [3.43, 9.36] | 7.11 [4.93, 9.76] | 1.20 |  |
| Invert job | 78.03 [50.61, 91.63] | 179.19 [148.95, 199.72] | 2.30 | 2,553,736 / 2,427,786 |
| Brightness and rotation job | 72.51 [54.93, 101.59] | 295.03 [272.24, 332.00] | 4.07 | 2,862,892 / 2,767,203 |
| Nine adjustments job | 87.28 [76.56, 101.16] | 296.89 [281.02, 419.18] | 3.40 | 3,539,120 / 3,442,485 |

## Second image with the combined executable

Options `--stock --input frame.png --rounds 3`. [Raw samples and validation](frame.json)

| Workload | Photobleed ms | PhotoCraft ms | Ratio | PNG bytes, Photobleed / PhotoCraft |
| --- | ---: | ---: | ---: | ---: |
| Open | 23.05 [20.83, 33.33] | 29.16 [28.55, 36.14] | 1.27 |  |
| Invert | 1.38 [1.37, 2.75] | 16.87 [14.71, 21.98] | 12.23 |  |
| Undo | 0.067 [0.018, 0.113] | 0.121 [0.070, 0.181] | 1.82 |  |
| Redo | 0.087 [0.069, 0.127] | 0.117 [0.025, 0.162] | 1.35 |  |
| Levels | 3.30 [3.19, 6.97] | 23.40 [21.17, 34.38] | 7.09 |  |
| Brightness and contrast | 3.05 [3.05, 6.67] | 19.82 [19.02, 20.06] | 6.49 |  |
| Rotate 90° | 3.38 [3.25, 5.41] | 150.03 [139.60, 151.95] | 44.38 |  |
| Scale to 50% | 11.38 [7.83, 12.04] | 16.75 [16.40, 18.28] | 1.47 |  |
| Duplicate layer | 0.933 [0.909, 1.09] | 0.049 [0.049, 0.276] | 0.05 |  |
| Gaussian blur | 18.32 [16.77, 25.06] | 42.99 [37.64, 45.16] | 2.35 |  |
| Export PNG | 16.82 [15.94, 21.58] | 82.59 [72.38, 102.61] | 4.91 | 1,780,921 / 1,532,612 |
| Start and print help | 16.49 [14.00, 17.34] | 6.08 [5.52, 7.77] | 0.37 |  |
| Invert job | 67.34 [64.88, 72.66] | 154.22 [153.21, 196.19] | 2.29 | 1,781,144 / 1,532,466 |
| Brightness and rotation job | 73.05 [43.51, 83.09] | 261.59 [246.40, 388.62] | 3.58 | 1,746,492 / 1,536,586 |
| Nine adjustments job | 67.44 [57.44, 68.24] | 278.55 [273.43, 349.06] | 4.13 | 1,706,742 / 1,527,814 |

## Help command startup

This [separate check](startup.json) rotated the order of the three programs on CPU 2. It used one warmup and 15 measured launches each, with output captured and no display. The programs printed their own help text.

- `photobleed` took 7.10 ms at the median, with a range of 6.83 to 7.30 ms.
- `photobleed-cli` took 2.42 ms at the median, with a range of 2.37 to 2.60 ms.
- `photocraft-cli` took 2.58 ms at the median, with a range of 2.41 to 2.88 ms.

## CPU use during a fresh Invert job

This separate check launched the combined Photobleed executable and the PhotoCraft CLI on the generated 1920 × 1080 texture. Each job opened the PNG, inverted it and saved a PNG. Every decoded result matched Pillow's inversion exactly. The script shuffled the six cases in each round with seed 384. It ran one warmup and five measured rounds. These [raw samples](cpu.json) are separate from the seven rounds above.

Each column reports its own median. CPU time adds user and system time across the child process's threads. For each launch, dividing CPU time by wall time gives the average number of logical CPUs in use. Waiting for I/O or scheduling can bring that number below one.

| Program | CPU settings | Wall time in ms | CPU time in ms | Average logical CPUs |
| --- | --- | ---: | ---: | ---: |
| Photobleed | Pinned to CPU 2 | 71.769 | 61.458 | 0.910 |
| Photobleed | Default, 16 CPUs | 52.767 | 97.493 | 1.840 |
| Photobleed | Environment limits, 16 CPUs | 58.317 | 97.327 | 1.845 |
| PhotoCraft | Pinned to CPU 2 | 392.658 | 375.782 | 0.952 |
| PhotoCraft | Default, 16 CPUs | 147.904 | 706.907 | 4.648 |
| PhotoCraft | Environment limits, 16 CPUs | 191.022 | 500.922 | 2.599 |

The two restricted configurations requested one thread through the environment variables listed in the raw samples. Only the pinned case also restricted Linux CPU affinity. With all 16 CPUs available, both programs still used more than one CPU despite the environment limits. Photobleed's PNG encoder chooses its worker count using CPU affinity.
