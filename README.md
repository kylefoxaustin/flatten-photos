# flatten-photos

A Python utility to recursively flatten nested photo and video directories into a single folder for easy bulk uploading to Google Photos, cloud storage, or backup systems.

## The Problem

You have years of photos scattered across hundreds of nested folders on your NAS or external drive. Uploading them to Google Photos means endless drag-and-drop from each subfolder. Life's too short.

## The Solution

This script crawls your entire photo library, finds all images and videos, and copies them into a single flat directory. Filename collisions are handled automatically, metadata is preserved, and unknown file types get sorted into a separate folder for manual review.

## Features

- **Recursive scanning** — Finds media files in all subdirectories
- **Smart collision handling** — Duplicate filenames get timestamped suffixes
- **Resume support** — Use `--skip-existing` to continue interrupted transfers
- **Unknown file handling** — Unrecognized formats go to a `beats_me/` subfolder for review
- **Metadata preservation** — Uses `shutil.copy2` to maintain timestamps and file attributes
- **Safety checks** — Prevents infinite recursion if destination is inside source
- **Symlink safe** — Won't follow symbolic links into loops
- **Dry run mode** — Preview what will happen before committing

## Supported Formats

**Images:** jpg, jpeg, png, gif, bmp, tiff, tif, webp, heic, heif, raw, cr2, cr3, nef, arw, dng, orf, rw2, pef, srw, raf

**Videos:** mp4, mov, avi, mkv, wmv, flv, webm, m4v, mpg, mpeg, 3gp, mts, m2ts, vob

Anything else gets moved to the `beats_me/` folder so you can decide what to do with it.

## Installation

No dependencies required — just Python 3.6+.

```bash
git clone https://github.com/kylefoxaustin/flatten-photos.git
cd flatten-photos
```

## Usage

```bash
# Preview what will be copied (recommended first step)
python flatten_photos.py /path/to/photos /path/to/destination --dry-run

# Run the actual copy
python flatten_photos.py /path/to/photos /path/to/destination

# Resume an interrupted copy
python flatten_photos.py /path/to/photos /path/to/destination --skip-existing

# See all skipped files (hidden, system, already exists)
python flatten_photos.py /path/to/photos /path/to/destination --verbose

# Include ALL files in main folder (not just images/videos)
python flatten_photos.py /path/to/photos /path/to/destination --all
```

## Options

| Flag | Short | Description |
|------|-------|-------------|
| `--dry-run` | `-n` | Show what would be copied without actually copying |
| `--skip-existing` | `-s` | Skip files that already exist in destination (resume mode) |
| `--verbose` | `-v` | Show skipped files (hidden, system, already exists) |
| `--quiet` | `-q` | Only show summary, not individual files |
| `--all` | `-a` | Copy ALL files to main folder, not just recognized media |

## Example Output

```
Source: /volume1/Photos
Destination: /volume1/AllPhotos
Unknown files: /volume1/AllPhotos/beats_me
Mode: COPY
File types: Images & Videos only
------------------------------------------------------------
[COPY]   vacation2019/IMG_001.jpg
[COPY]   vacation2019/IMG_002.jpg
[RENAME] christmas/IMG_001.jpg -> IMG_001_20250114_032156_0001.jpg
[BEATS_ME] old_scans/PHOTO001.pcd
------------------------------------------------------------
Total files processed: 15234
Media files found: 14892
Unknown files (-> beats_me): 342
Skipped (hidden/system): 891
Files copied: 15234
Filename collisions resolved: 47

Unknown file types found:
  .pcd: 200
  .txt: 142

✓ COMPLETE! 15234 files copied in 2h 34m 12s
```

## License

MIT License — see [LICENSE](LICENSE) for details.

## Maintainer

**Kyle Fox** — [GitHub](https://github.com/kylefoxaustin)

## Contributing

Issues and pull requests welcome. This scratched my own itch; hopefully it helps you too.
