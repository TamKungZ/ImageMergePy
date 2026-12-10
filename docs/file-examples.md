# File and folder examples

These before-and-after examples reflect ImageMerge's **Merge folders**,
**Add to library**, and **Tidy a folder** views. ImageMerge processes supported
photos and videos; other files are left alone.

## Merge folders

Merge adds media from several source folders to one library. Each source folder
can have its own optional prefix.

Before:

```text
Trip/
├── 2.jpg
├── 10.jpg
└── 3.mp4

Phone/
├── 1.png
└── 2.mov

Library/
└── 0001.jpg
```

After, with `trip` and `phone` prefixes:

```text
Library/
├── 0001.jpg
├── phone-0002.png
├── trip-0003.jpg
├── trip-0004.jpg
├── trip-0005.mp4
└── phone-0006.mov
```

Existing numbered files stay first. New files are numbered continuously;
images come before videos, with each type grouped by extension. Within the
same extension, names such as `2.jpg` and `10.jpg` sort numerically.

Prefixes are made lowercase, spaces become hyphens, and other unsupported
characters are replaced with hyphens. For example, `Vacation Photos` becomes
`vacation-photos`. A prefix with no usable characters is ignored.

## Add to library

This view keeps the existing numbered files in order, then adds media from
other folders. It does not add a folder prefix to imported files.

Before:

```text
Library/
├── 0001.jpg
└── 0002.mp4

New files/
├── 1.png
└── 2.mov
```

After:

```text
Library/
├── 0001.jpg
├── 0002.mp4
├── 0003.png
└── 0004.mov
```

## Tidy a folder

Tidy renames supported media in the selected folder. Files already named with
a four-digit sequence keep their relative order. Other files are organized
after them by media type and extension. Among hand-named files with the same
extension, older modified files come first.

Before:

```text
Photos/
├── 2.jpg       (modified earlier)
├── 10.jpg      (modified later)
├── 1.png
├── clip.mp4
└── notes.pdf
```

After:

```text
Photos/
├── 0001.png
├── 0002.jpg
├── 0003.jpg
├── 0004.mp4
└── notes.pdf
```

Tidy also closes gaps in an existing sequence:

```text
Before:  0001.jpg, 0003.jpg, photo.jpg
After:   0001.jpg, 0002.jpg, 0003.jpg
```

## Copy, move, or delete source files

When merging folders, choose what happens to the originals:

| Choice | Library | Source folder |
|---|---|---|
| Copy | A numbered copy is added. | Original media stays. |
| Move | Media is moved to the library. | Successfully processed media is removed. |
| Copy, then delete | A numbered copy is added. | Originals are removed after copying succeeds. |

For example:

```text
Before:
Downloads/
├── photo.jpg
└── notes.pdf

Library/
└── (empty)
```

After choosing Copy:

```text
Downloads/
├── photo.jpg
└── notes.pdf

Library/
└── 0001.jpg
```

After choosing Move or Copy, then delete:

```text
Downloads/
└── notes.pdf

Library/
└── 0001.jpg
```

With Move or Copy, then delete, a source file skipped as a duplicate is also
removed because the matching file is already in the library.

## Skip or remove duplicates

Files with identical content and the same extension count as duplicates. When
adding media, duplicates already in the library or earlier in the import are
skipped.

Before:

```text
Library/
└── 0001.jpg          (a different photo)

Incoming/
├── holiday.jpg       (same photo)
└── another-copy.jpg  (same photo)
```

After importing:

```text
Library/
├── 0001.jpg
└── 0002.jpg
```

Only one of the identical incoming files is added. With Copy, both originals
stay in the source folder.

If **Keep duplicates** is selected, both incoming files are added:

```text
Library/
├── 0001.jpg
├── 0002.jpg
└── 0003.jpg
```

In Tidy, turn on duplicate removal to keep the first matching file in the
folder and remove later copies. Files with the same image content but
different extensions, such as `.jpg` and `.png`, are treated as different
files.

Before, with `first.jpg` modified earlier than `copy.jpg`:

```text
Photos/
├── first.jpg
├── copy.jpg
└── same-photo.png
```

After enabling duplicate removal:

```text
Photos/
├── 0001.png
└── 0002.jpg
```

`copy.jpg` is removed. `same-photo.png` stays because its extension differs.

## Clear old media

Clearing the output removes supported media before adding new files. Documents
and other unsupported files remain. In the app, this option is available in
Merge; the command-line version also supports it when adding to a library.

Before:

```text
Library/
├── 0001.jpg
├── old-video.mp4
└── notes.txt

New photos/
└── beach.png
```

After:

```text
Library/
├── 0001.png
└── notes.txt
```

## Preview without changing files

The command-line preview shows the planned result without changing the source
or library. For example, previewing a move leaves both folders as they were.
Before and after the preview:

```text
Downloads/
└── photo.jpg

Library/
└── 0001.png
```

The preview uses temporary staging and may need extra disk space.

## Safe mode and cancellation

Safe mode is on by default. ImageMerge stages changes and applies them after
processing completes. If a job is cancelled before then, the original files
and existing library media remain unchanged:

```text
Downloads/
└── photo.jpg

Library/
└── 0001.png
```

## Skipped files and folders

Files that are not supported media, such as `notes.pdf`, are not imported or
renamed. ImageMerge also ignores macOS sidecar files such as `._photo.jpg` and
generated or trash folders such as `@eaDir`, `.AppleDouble`, `.thumbnails`,
`$RECYCLE.BIN`, `.Trash`, `.Trash-*`, and its own temporary workspace folder.

For example:

```text
Photos/
├── IMG_1.JPG
├── notes.pdf
├── ._IMG_1.JPG
└── @eaDir/
    └── thumbnail.jpg
```

Only `IMG_1.JPG` is added to the library. `notes.pdf` stays in the source
folder; the sidecar and thumbnail folder are ignored.

## Supported media

Images: `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.gif`, `.tiff`

Videos: `.mp4`, `.mov`, `.mkv`, `.avi`, `.webm`, `.m4v`, `.wmv`, `.flv`, `.ts`,
`.mts`

Extensions are case-insensitive, and output extensions are lowercase.
