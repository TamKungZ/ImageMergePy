# File and folder examples

These before-and-after examples reflect ImageMerge's **Merge folders**,
**Add to library**, and **Tidy a folder** views. ImageMerge processes supported
photos and videos; other files are left alone. The file-by-file notes show
which original becomes each output file, stays in place, or is skipped.

## Merge folders

Merge adds media from several source folders to one library. Each source folder
can have its own optional prefix.

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before</th><th align="left">After</th></tr></thead>
<tbody><tr>
<td><pre>Trip/
├── IMG_2.JPG
├── IMG_2 (1).JPG
├── IMG_10.JPG
└── clip.mp4

Phone/
├── 1.png
├── 2.png
├── IMG_1.MOV
└── IMG_2.MOV

Library/
├── 0001.jpg
├── 0002.png
├── 0003.mp4
├── 0004.jpg
└── 0005.png</pre></td>
<td><pre>Library/
├── 0001.jpg
├── 0002.png
├── 0003.mp4
├── 0004.jpg
├── 0005.png
├── 0006.png
├── 0007.png
├── trip-0008.jpg
├── trip-0009.jpg
├── trip-0010.jpg
├── trip-0011.mp4
├── 0012.mov
└── 0013.mov</pre></td>
</tr></tbody>
</table>

Only the Trip folder has the `trip` prefix set. Phone is left at the default
blank prefix, so its files have no prefix. The library already contains five
files; they keep their order, and imported files continue numbering after them.
This result assumes the imported files are not duplicates of files already in
the library or of each other. By default, matching content with the same
extension is skipped. New files are grouped by media type and extension, and
names such as `2.jpg` and `10.jpg` sort numerically within the same extension.

Prefixes are made lowercase, spaces become hyphens, and other unsupported
characters are replaced with hyphens. For example, `Vacation Photos` becomes
`vacation-photos`. A prefix with no usable characters is ignored.

File-by-file result (assuming none of the imported files are duplicates):

| Result in Library | Original file or status |
|---|---|
| `0001.jpg` | Existing `Library/0001.jpg` (kept) |
| `0002.png` | Existing `Library/0002.png` (kept) |
| `0003.mp4` | Existing `Library/0003.mp4` (kept) |
| `0004.jpg` | Existing `Library/0004.jpg` (kept) |
| `0005.png` | Existing `Library/0005.png` (kept) |
| `0006.png` | `Phone/1.png` |
| `0007.png` | `Phone/2.png` |
| `trip-0008.jpg` | `Trip/IMG_2.JPG` |
| `trip-0009.jpg` | `Trip/IMG_2 (1).JPG` |
| `trip-0010.jpg` | `Trip/IMG_10.JPG` |
| `trip-0011.mp4` | `Trip/clip.mp4` |
| `0012.mov` | `Phone/IMG_1.MOV` |
| `0013.mov` | `Phone/IMG_2.MOV` |

## Add to library

This view keeps the existing numbered files in order, then adds media from
other folders. It does not add a folder prefix to imported files.

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before</th><th align="left">After</th></tr></thead>
<tbody><tr>
<td><pre>Library/
├── 0001.jpg
└── 0002.mp4

New files/
├── 1.png
└── 2.mov</pre></td>
<td><pre>Library/
├── 0001.jpg
├── 0002.mp4
├── 0003.png
└── 0004.mov</pre></td>
</tr></tbody>
</table>

| Result in Library | Original file or status |
|---|---|
| `0001.jpg` | Existing file (kept) |
| `0002.mp4` | Existing file (kept) |
| `0003.png` | `New files/1.png` |
| `0004.mov` | `New files/2.mov` |

## Tidy a folder

Tidy renames supported media in the selected folder. Files already named with
a four-digit sequence keep their relative order. Other files are organized
after them by media type and extension. Among hand-named files with the same
extension, older modified files come first.

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before</th><th align="left">After</th></tr></thead>
<tbody><tr>
<td><pre>Photos/
├── 2.jpg       (modified earlier)
├── 10.jpg      (modified later)
├── 1.png
├── clip.mp4
└── notes.pdf</pre></td>
<td><pre>Photos/
├── 0001.png
├── 0002.jpg
├── 0003.jpg
├── 0004.mp4
└── notes.pdf</pre></td>
</tr></tbody>
</table>

| Result in Photos | Original file or status |
|---|---|
| `0001.png` | `1.png` |
| `0002.jpg` | `2.jpg` (modified earlier) |
| `0003.jpg` | `10.jpg` (modified later) |
| `0004.mp4` | `clip.mp4` |
| `notes.pdf` | Unchanged |

Tidy also closes gaps in an existing sequence:

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before</th><th align="left">After</th></tr></thead>
<tbody><tr>
<td><pre>Library/
├── 0001.jpg
├── 0003.jpg
└── photo.jpg</pre></td>
<td><pre>Library/
├── 0001.jpg
├── 0002.jpg
└── 0003.jpg</pre></td>
</tr></tbody>
</table>

| Result in Library | Original file or status |
|---|---|
| `0001.jpg` | `0001.jpg` (kept) |
| `0002.jpg` | `0003.jpg` (renumbered to close the gap) |
| `0003.jpg` | `photo.jpg` |

## Names with `(1)` or `(2)`

The parenthetical number groups files before the number in the filename:
unsuffixed files first, then `(1)`, `(2)`, and so on. Within each group, the
filename number sorts ascending. Merge orders these files as shown; the
parenthetical suffix is not kept in the new filename:

| Source file | Output file |
|---|---|
| `IMG_2.JPG` | `0001.jpg` |
| `IMG_3.JPG` | `0002.jpg` |
| `IMG_2 (1).JPG` | `0003.jpg` |
| `IMG_3 (1).JPG` | `0004.jpg` |
| `IMG_2 (2).JPG` | `0005.jpg` |
| `IMG_3 (2).JPG` | `0006.jpg` |

The same grouping applies to names such as `2.jpg`, `3.jpg`, `2 (1).jpg`, and
`3 (1).jpg`. In Tidy, already-numbered output files keep their sequence. Among
hand-named files of the same extension, suffix group comes first, then the
number in the filename; modified time breaks ties. A name such as
`holiday (1).jpg` is in the `(1)` group even though it has no leading number.

## Copy, move, or delete source files

When merging folders, choose what happens to the originals:

| Choice | Library | Source folder |
|---|---|---|
| Copy | A numbered copy is added. | Original media stays. |
| Move | Media is moved to the library. | Successfully processed media is removed. |
| Copy, then delete | A numbered copy is added. | Originals are removed after copying succeeds. |

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before</th><th align="left">After choosing Copy</th></tr></thead>
<tbody><tr>
<td><pre>Downloads/
├── photo.jpg
└── notes.pdf

Library/
└── (empty)</pre></td>
<td><pre>Downloads/
├── photo.jpg
└── notes.pdf

Library/
└── 0001.jpg</pre></td>
</tr></tbody>
</table>

| Original file | Copy result |
|---|---|
| `Downloads/photo.jpg` | Kept in Downloads and copied to `Library/0001.jpg` |
| `Downloads/notes.pdf` | Left in Downloads; not processed |

After a successful Move or Copy, then delete:

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before</th><th align="left">After</th></tr></thead>
<tbody><tr>
<td><pre>Downloads/
├── photo.jpg
└── notes.pdf

Library/
└── (empty)</pre></td>
<td><pre>Downloads/
└── notes.pdf

Library/
└── 0001.jpg</pre></td>
</tr></tbody>
</table>

| Original file | Move or Copy, then delete result |
|---|---|
| `Downloads/photo.jpg` | Moved/copied to `Library/0001.jpg`; removed from Downloads |
| `Downloads/notes.pdf` | Left in Downloads; not processed |

With Move or Copy, then delete, a source file skipped as a duplicate is also
removed because the matching file is already in the library.

## Skip or remove duplicates

Files with identical content and the same extension count as duplicates. When
adding media, duplicates already in the library or earlier in the import are
skipped.

Assume the two incoming JPGs have identical content, the existing library
photo is different, and `holiday.jpg` sorts first:

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before</th><th align="left">After importing</th></tr></thead>
<tbody><tr>
<td><pre>Library/
└── 0001.jpg          (a different photo)

Incoming/
├── holiday.jpg       (same photo)
└── another-copy.jpg  (same photo)</pre></td>
<td><pre>Library/
├── 0001.jpg
└── 0002.jpg</pre></td>
</tr></tbody>
</table>

| Original file | Import result |
|---|---|
| `Library/0001.jpg` | Kept; it is a different photo |
| `Incoming/holiday.jpg` | Added as `Library/0002.jpg` |
| `Incoming/another-copy.jpg` | Skipped as a duplicate of `holiday.jpg` |

Only one of the identical incoming files is added. With Copy, both originals
stay in the source folder. If **Keep duplicates** is selected, both incoming
files are added:

```text
Library/
├── 0001.jpg
├── 0002.jpg
└── 0003.jpg
```

With **Keep duplicates** selected:

| Original file | Import result |
|---|---|
| `Incoming/holiday.jpg` | Added as `Library/0002.jpg` |
| `Incoming/another-copy.jpg` | Added as `Library/0003.jpg` |

In Tidy, turn on duplicate removal to keep the first matching file in the
folder and remove later copies. Files with the same image content but
different extensions, such as `.jpg` and `.png`, are treated as different
files.

Before, with `first.jpg` modified earlier than `copy.jpg`:

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before</th><th align="left">After removing duplicates</th></tr></thead>
<tbody><tr>
<td><pre>Photos/
├── first.jpg
├── copy.jpg
└── same-photo.png</pre></td>
<td><pre>Photos/
├── 0001.png
└── 0002.jpg</pre></td>
</tr></tbody>
</table>

| Result in Photos | Original file or status |
|---|---|
| `0001.png` | `same-photo.png` (kept; different extension) |
| `0002.jpg` | `first.jpg` (kept; older) |
| — | `copy.jpg` (removed as a duplicate) |

`copy.jpg` is removed. `same-photo.png` stays because its extension differs.

## Clear old media

Clearing the output removes supported media before adding new files. Documents
and other unsupported files remain. In the app, this option is available in
Merge; the command-line version also supports it when adding to a library.

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before</th><th align="left">After</th></tr></thead>
<tbody><tr>
<td><pre>Library/
├── 0001.jpg
├── old-video.mp4
└── notes.txt

New photos/
└── beach.png</pre></td>
<td><pre>Library/
├── 0001.png
└── notes.txt</pre></td>
</tr></tbody>
</table>

| Original file | Result |
|---|---|
| `Library/0001.jpg` | Removed before importing |
| `Library/old-video.mp4` | Removed before importing |
| `Library/notes.txt` | Kept |
| `New photos/beach.png` | Added as `Library/0001.png` |

## Preview without changing files

The command-line preview shows the planned result without changing the source
or library. For example, previewing a move leaves both folders as they were.

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Before preview</th><th align="left">After preview</th></tr></thead>
<tbody><tr>
<td><pre>Downloads/
└── photo.jpg

Library/
└── 0001.png</pre></td>
<td><pre>Downloads/
└── photo.jpg

Library/
└── 0001.png</pre></td>
</tr></tbody>
</table>

The preview uses temporary staging and may need extra disk space.

## Safe mode and cancellation

Safe mode is on by default. ImageMerge stages changes and applies them after
processing completes. If a job is cancelled before then, the original files
and existing library media remain unchanged.

## Skipped files and folders

Files that are not supported media, such as `notes.pdf`, are not imported or
renamed. ImageMerge also ignores macOS sidecar files such as `._photo.jpg` and
generated or trash folders such as `@eaDir`, `.AppleDouble`, `.thumbnails`,
`$RECYCLE.BIN`, `.Trash`, `.Trash-*`, and its own temporary workspace folder.

<table style="width:100%; table-layout:fixed;">
<thead><tr><th align="left">Source folder</th><th align="left">Library</th></tr></thead>
<tbody><tr>
<td><pre>Photos/
├── IMG_1.JPG
├── notes.pdf
├── ._IMG_1.JPG
└── @eaDir/
    └── thumbnail.jpg</pre></td>
<td><pre>Library/
└── 0001.jpg</pre></td>
</tr></tbody>
</table>

| Source item | Result |
|---|---|
| `Photos/IMG_1.JPG` | Added as `Library/0001.jpg` |
| `Photos/notes.pdf` | Left in `Photos`; not processed |
| `Photos/._IMG_1.JPG` | Ignored as a macOS sidecar |
| `Photos/@eaDir/thumbnail.jpg` | Ignored with the thumbnail folder |

`notes.pdf` stays in the source folder; the sidecar and thumbnail folder are
ignored.

## Supported media

Images: `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.gif`, `.tiff`

Videos: `.mp4`, `.mov`, `.mkv`, `.avi`, `.webm`, `.m4v`, `.wmv`, `.flv`, `.ts`,
`.mts`

Extensions are case-insensitive, and output extensions are lowercase.
