# Photobleed and PhotoCraft CPU timings

[Download the PNG job summary](photobleed-vs-photocraft.png) or [the full table of 15 measurements](photobleed-vs-photocraft-full.png).

These results compare the optimized Linux binaries with the published PhotoCraft CLI 0.24.6 on an Intel Core 7 240H. They measure two 1920 × 1080 images. They do not measure graphics hardware, desktop latency, memory use, other formats or large layer stacks.

The tables show median wall time in milliseconds, with the minimum and maximum in brackets. The ratio divides PhotoCraft's median by Photobleed's. A ratio above 1 favors Photobleed. Small changes and submillisecond times are sensitive to scheduling. PNG sizes are bytes in the last round, with Photobleed first.

## Method

The script ran one validation pass, one warmup and seven measured rounds for each configuration. It alternated which program ran first. The second image used three measured rounds. Each configuration used two persistent processes on the same host. Both programs used CPU rendering with no display. Unpinned runs allowed all 16 logical CPUs and used each runtime's default thread count. Both programs can use multiple CPUs. Photobleed runs the pixel edits on one thread. Its PNG encoder can use up to eight threads, including the caller. The controlled run restricted both programs to logical CPU 2 and set the thread environment variables to one. This also selects Photobleed's serial PNG encoder. Files were on Btrfs under `$HOME/.cache`. File timings include the programs' own save and synchronization behavior. The JSON reports replace the user's home path with `$HOME`.

The first eleven rows measure requests and replies over pipes with each editor already running. A separate undo restores the input after each edit. Undo and Redo follow Invert. The last four rows include process startup. The help command prints the program's usage. Each of the other three commands reads the input PNG and writes an output PNG. The last job repeats a sequence of three adjustments three times. It applies Levels, Brightness and Contrast, then Invert. The lossless PNG compression settings differ. Photobleed writes RGB for a full, opaque Background. It uses GIO with zlib level 1 for parallel compression and libdeflate level 1 for serial compression. The PNG bytes and file sizes can change with CPU affinity.

The script decoded each operation's result to RGBA in the validation pass. It also checked the exports and job outputs after the last round. All comparisons matched exactly except for rounding in Gaussian blur. Its largest difference was one level in an 8-bit channel. The script checks Undo against the input, Redo against Invert and layer count after Duplicate.

See [the benchmark instructions](../README.md#cpu-benchmarks). Run each case separately with a new report path. The second image has a hash in its report. It is not distributed here. The other cases use the generated texture.

## Default executable, default CPU settings

Options `--stock`. [Raw samples and validation](stock.json)

| Workload | Photobleed ms | PhotoCraft ms | Ratio | PNG bytes, Photobleed / PhotoCraft |
| --- | ---: | ---: | ---: | ---: |
| Open | 31.40 [16.99, 48.95] | 39.52 [35.09, 69.43] | 1.26 |  |
| Invert | 1.98 [1.06, 2.26] | 17.42 [13.45, 32.78] | 8.78 |  |
| Undo | 0.048 [0.021, 0.236] | 0.135 [0.061, 0.181] | 2.81 |  |
| Redo | 0.052 [0.010, 0.188] | 0.059 [0.018, 0.243] | 1.14 |  |
| Levels | 5.16 [2.13, 6.83] | 20.79 [18.54, 40.60] | 4.03 |  |
| Brightness and contrast | 4.91 [2.07, 6.52] | 18.06 [12.87, 26.45] | 3.67 |  |
| Rotate 90° | 3.95 [1.64, 6.26] | 162.32 [132.01, 215.85] | 41.07 |  |
| Scale to 50% | 10.84 [4.70, 18.43] | 17.37 [14.69, 21.40] | 1.60 |  |
| Duplicate layer | 0.027 [0.012, 0.111] | 0.058 [0.045, 0.215] | 2.12 |  |
| Gaussian blur | 26.66 [10.73, 44.23] | 43.91 [36.80, 49.25] | 1.65 |  |
| Export PNG | 40.41 [20.74, 59.19] | 96.40 [86.35, 110.76] | 2.39 | 2,554,457 / 2,427,637 |
| Start and print help | 6.37 [4.86, 12.38] | 6.40 [4.90, 7.28] | 1.00 |  |
| Invert job | 89.12 [65.85, 132.16] | 174.89 [159.32, 242.68] | 1.96 | 2,553,736 / 2,427,786 |
| Brightness and rotation job | 84.48 [79.72, 177.26] | 295.35 [285.64, 396.01] | 3.50 | 2,862,892 / 2,767,203 |
| Nine adjustments job | 96.35 [84.25, 126.70] | 308.04 [252.89, 385.33] | 3.20 | 3,539,120 / 3,442,485 |

## Default executable, one CPU

Options `--cpu 2`. [Raw samples and validation](single.json)

| Workload | Photobleed ms | PhotoCraft ms | Ratio | PNG bytes, Photobleed / PhotoCraft |
| --- | ---: | ---: | ---: | ---: |
| Open | 18.39 [16.88, 21.50] | 26.54 [22.22, 84.82] | 1.44 |  |
| Invert | 1.12 [0.900, 1.46] | 56.72 [49.05, 140.69] | 50.74 |  |
| Undo | 0.014 [0.013, 0.018] | 0.048 [0.044, 0.079] | 3.35 |  |
| Redo | 0.006 [0.006, 0.007] | 0.015 [0.013, 0.031] | 2.51 |  |
| Levels | 2.69 [2.46, 3.30] | 91.31 [78.08, 169.08] | 33.97 |  |
| Brightness and contrast | 2.50 [2.24, 3.05] | 76.43 [61.28, 109.36] | 30.57 |  |
| Rotate 90° | 1.92 [1.79, 3.25] | 113.71 [90.68, 145.04] | 59.15 |  |
| Scale to 50% | 6.12 [5.65, 7.13] | 34.60 [26.60, 40.37] | 5.65 |  |
| Duplicate layer | 0.011 [0.010, 0.013] | 0.053 [0.040, 0.070] | 4.74 |  |
| Gaussian blur | 13.10 [12.17, 15.50] | 112.96 [88.53, 133.42] | 8.62 |  |
| Export PNG | 36.94 [32.97, 45.53] | 294.25 [241.51, 323.43] | 7.97 | 2,470,376 / 2,427,637 |
| Start and print help | 3.40 [3.10, 4.35] | 3.21 [2.73, 4.75] | 0.94 |  |
| Invert job | 67.15 [61.25, 84.71] | 346.84 [302.67, 610.17] | 5.16 | 2,470,336 / 2,427,786 |
| Brightness and rotation job | 77.18 [68.05, 96.83] | 426.08 [402.72, 733.63] | 5.52 | 2,797,294 / 2,767,203 |
| Nine adjustments job | 95.47 [84.00, 99.18] | 897.86 [820.44, 1876.92] | 9.40 | 3,524,287 / 3,442,485 |

## Standalone CLI, default CPU settings

Options `--stock --photobleed build/photobleed-cli`. [Raw samples and validation](headless.json)

| Workload | Photobleed ms | PhotoCraft ms | Ratio | PNG bytes, Photobleed / PhotoCraft |
| --- | ---: | ---: | ---: | ---: |
| Open | 25.74 [22.86, 29.30] | 32.33 [28.85, 65.38] | 1.26 |  |
| Invert | 1.29 [1.17, 1.43] | 13.83 [11.92, 27.92] | 10.69 |  |
| Undo | 0.021 [0.019, 0.108] | 0.123 [0.045, 0.161] | 5.82 |  |
| Redo | 0.093 [0.010, 0.138] | 0.040 [0.017, 0.235] | 0.43 |  |
| Levels | 3.43 [3.11, 3.75] | 17.62 [16.07, 36.51] | 5.14 |  |
| Brightness and contrast | 3.25 [3.00, 5.63] | 16.99 [12.42, 25.55] | 5.23 |  |
| Rotate 90° | 2.40 [2.04, 4.29] | 129.78 [118.15, 262.95] | 53.99 |  |
| Scale to 50% | 8.50 [7.49, 9.51] | 16.82 [15.78, 26.52] | 1.98 |  |
| Duplicate layer | 0.023 [0.017, 0.221] | 0.052 [0.043, 0.081] | 2.24 |  |
| Gaussian blur | 18.84 [15.73, 22.10] | 37.94 [33.36, 56.90] | 2.01 |  |
| Export PNG | 26.74 [23.19, 42.54] | 86.07 [77.49, 111.46] | 3.22 | 2,554,457 / 2,427,637 |
| Start and print help | 5.12 [4.58, 8.16] | 6.65 [5.65, 8.15] | 1.30 |  |
| Invert job | 69.54 [58.12, 81.01] | 162.73 [150.65, 231.79] | 2.34 | 2,553,736 / 2,427,786 |
| Brightness and rotation job | 71.55 [53.39, 100.58] | 285.52 [248.09, 338.92] | 3.99 | 2,862,892 / 2,767,203 |
| Nine adjustments job | 76.26 [65.13, 124.37] | 289.02 [266.21, 316.84] | 3.79 | 3,539,120 / 3,442,485 |

## Second image with the default executable

Options `--stock --input frame.png --rounds 3`. [Raw samples and validation](frame.json)

| Workload | Photobleed ms | PhotoCraft ms | Ratio | PNG bytes, Photobleed / PhotoCraft |
| --- | ---: | ---: | ---: | ---: |
| Open | 23.25 [13.42, 31.70] | 34.63 [21.15, 39.73] | 1.49 |  |
| Invert | 1.12 [0.940, 1.85] | 18.90 [11.64, 20.80] | 16.86 |  |
| Undo | 0.028 [0.011, 0.169] | 0.142 [0.053, 0.147] | 5.03 |  |
| Redo | 0.007 [0.007, 0.099] | 0.031 [0.017, 0.124] | 4.24 |  |
| Levels | 2.73 [2.17, 4.64] | 23.31 [15.02, 25.62] | 8.53 |  |
| Brightness and contrast | 2.59 [2.07, 5.26] | 17.98 [13.71, 20.16] | 6.94 |  |
| Rotate 90° | 1.86 [1.46, 3.29] | 171.41 [130.80, 189.39] | 92.27 |  |
| Scale to 50% | 6.63 [4.70, 11.23] | 18.33 [14.09, 20.60] | 2.76 |  |
| Duplicate layer | 0.012 [0.012, 0.144] | 0.055 [0.047, 0.063] | 4.68 |  |
| Gaussian blur | 14.28 [10.45, 23.24] | 51.79 [37.59, 65.57] | 3.63 |  |
| Export PNG | 19.42 [19.15, 21.27] | 82.38 [75.07, 94.08] | 4.24 | 1,780,921 / 1,532,612 |
| Start and print help | 7.24 [3.36, 7.30] | 7.02 [4.37, 7.58] | 0.97 |  |
| Invert job | 68.39 [47.96, 74.16] | 135.25 [128.13, 460.26] | 1.98 | 1,781,144 / 1,532,466 |
| Brightness and rotation job | 71.78 [51.00, 80.04] | 272.16 [261.20, 587.19] | 3.79 | 1,746,492 / 1,536,586 |
| Nine adjustments job | 46.47 [40.18, 49.29] | 303.62 [243.88, 489.80] | 6.53 | 1,706,742 / 1,527,814 |

## Comparison with the previous Photobleed build

This [separate run](before-after.json) alternated the [previous release](https://github.com/voltati/photobleed/tree/0baf2c0d1e6f07c7cd864f95fdddbff2c645a879) and the new build on the generated image. It allowed all 16 CPUs and used one warmup and 15 measured rounds. Each round launched a new process for help. In a separate persistent session it opened the input, duplicated the pixel layer and inverted the duplicate. Every pair left two layers and produced exactly the expected RGBA pixels. Each column gives its own median in milliseconds.

| Build | Start and print help | Duplicate | First Invert | Duplicate and Invert |
| --- | ---: | ---: | ---: | ---: |
| 0baf2c0 | 10.814 | 0.829 | 1.252 | 2.033 |
| Current | 4.756 | 0.110 | 1.103 | 1.215 |

The new executable loads the graphical toolkit only when it starts the desktop program. The extra process replacement on a desktop launch was not timed.

## Help command startup

This [separate check](startup.json) rotated the order of the three programs on CPU 2. It used one warmup and 15 measured launches each, with output captured and no display. The programs printed their own help text.

- `photobleed` took 2.38 ms at the median, with a range of 2.33 to 2.49 ms.
- `photobleed-cli` took 2.38 ms at the median, with a range of 2.32 to 2.50 ms.
- `photocraft-cli` took 2.42 ms at the median, with a range of 2.37 to 2.69 ms.

## Warm history and editing a duplicate

The main tables time Undo and Redo immediately after a full image inversion. These short intervals include both processes and the pipes between them. To see how much the result changes with repeated use, the separate `--history` run alternated 100-cycle blocks between programs. Each cycle sent Undo, Redo and a read-only Inspect request over the same connection. Inspect includes each editor's own work. Its duration can affect the next Undo. The table keeps these times separate without subtracting Inspect. After one warmup block, the script measured 2,000 cycles per program and verified the final pixels against Pillow's inversion.

The times below are microseconds per reply. Brackets show the 10th and 90th percentiles. The [default settings](history-stock.json) and [CPU 2](history-single.json) reports also include minima, maxima and sample counts.

| Settings | Program | Undo | Redo | Inspect |
| --- | --- | ---: | ---: | ---: |
| Default | Photobleed | 6.79 [6.15, 9.08] | 6.78 [6.14, 8.98] | 7.12 [6.41, 9.53] |
| Default | PhotoCraft | 17.73 [15.55, 27.54] | 13.70 [12.19, 18.92] | 202.74 [175.95, 283.00] |
| CPU 2 | Photobleed | 4.71 [4.50, 4.99] | 4.64 [4.43, 4.92] | 4.89 [4.68, 5.19] |
| CPU 2 | PhotoCraft | 15.57 [14.74, 17.64] | 10.23 [9.84, 11.07] | 176.62 [159.96, 196.71] |

In an [earlier run of the same sequence](history-previous.json) at default settings, Photobleed `0baf2c0` took 6.04 µs for Undo and 5.98 µs for Redo. PhotoCraft took 13.48 and 10.97 µs. Both programs took longer in the new run, even though the PhotoCraft binary stayed the same. These separate runs do not establish that the changes to request handling made Undo or Redo faster.

Duplicating a pixel layer now shares its image until a change requires independent pixels. Masks still copy on duplication. Changing the original can copy its pixels for the remaining duplicates. This test changes the new layer, so it does not measure that case. The following test includes the first Invert on the new layer. Each of seven pairs starts with a newly opened image in a running process. The script checks the two layers and decoded output after every pair. The total is the median of the seven sums, in milliseconds. Each component has its own median.

| Settings | Program | Duplicate | First Invert | Total |
| --- | --- | ---: | ---: | ---: |
| Default | Photobleed | 0.095 | 1.831 | 1.926 |
| Default | PhotoCraft | 0.692 | 22.538 | 23.308 |
| CPU 2 | Photobleed | 0.022 | 0.791 | 0.812 |
| CPU 2 | PhotoCraft | 0.432 | 51.724 | 52.156 |

## CPU use during a fresh Invert job

This separate check launched the default Photobleed executable and the PhotoCraft CLI on the generated 1920 × 1080 texture. Each job opened the PNG, inverted it and saved a PNG. Every decoded result matched Pillow's inversion exactly. The script shuffled the six cases in each round with seed 384. It ran one warmup and five measured rounds. These [raw samples](cpu.json) are separate from the seven rounds above.

Each column reports its own median. CPU time adds user and system time across the child process's threads. For each launch, dividing CPU time by wall time gives the average number of logical CPUs in use. Waiting for I/O or scheduling can bring that number below one.

| Program | CPU settings | Wall time in ms | CPU time in ms | Average logical CPUs |
| --- | --- | ---: | ---: | ---: |
| Photobleed | Pinned to CPU 2 | 93.781 | 67.722 | 0.811 |
| Photobleed | Default, 16 CPUs | 81.225 | 130.809 | 1.814 |
| Photobleed | Environment limits, 16 CPUs | 71.819 | 112.097 | 1.715 |
| PhotoCraft | Pinned to CPU 2 | 494.733 | 477.661 | 0.965 |
| PhotoCraft | Default, 16 CPUs | 154.780 | 708.175 | 4.690 |
| PhotoCraft | Environment limits, 16 CPUs | 203.290 | 535.443 | 2.838 |

The two restricted configurations requested one thread through the environment variables listed in the raw samples. Only the pinned case also restricted Linux CPU affinity. With all 16 CPUs available, both programs still used more than one CPU despite the environment limits. Photobleed's PNG encoder chooses its worker count using CPU affinity.
