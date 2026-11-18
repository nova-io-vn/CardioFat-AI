# Phase 5.3B - DICOM Folder Import

## Status

Backend and client folder-import implementation is present. Synthetic API integration tests passed. Browser folder selection and drag/drop were **NOT_TESTED** interactively.

## Flow

1. Web uses Chromium/Edge `webkitdirectory` folder selection, a separate multi-file fallback, and recursive `webkitGetAsEntry()` folder drop where available.
2. Desktop offers a folder picker and recursive file enumeration; it calls the same local API.
3. Both clients submit one multipart batch. The backend ignores supplied upload filenames and assigns internal staging filenames.
4. The existing `discover_series()` strict pydicom parser groups by Study/Series UID; extension is not a classifier. `validate_series()` and Phase 1 `load_series()` validate physical geometry, order by physical position, decode, and apply HU rescale once.
5. Valid groups persist into generated, separate local study workspaces. A repeat import receives new IDs and does not overwrite an earlier workspace.
6. The response provides uploaded, readable DICOM, accepted, rejected file counts; per-series result codes; aggregate issue codes; and imported internal series references. Patient tags, UIDs and filenames are omitted.

## Limits

- Defaults remain 512 MiB, 5000 multipart files, and 25 million voxels per volume. The required 44?60-instance case is covered; larger stress tests were not run.
- Standard Part 10 files without a `.dcm` extension are supported by the tested strict parser. Headerless/raw datasets without DICOM File Meta Information are not established as supported.
- Upload byte progress is determinate; during server validation/loading the UI reports an indeterminate validation state, not a true per-file processing percentage.
- Invalid UID instances and duplicates are summarized by issue codes; they are not individually tied back to original filenames.
- Browser directory APIs are browser-dependent. Multi-file picker is the fallback; no browser was available for manual verification in this session.
- Desktop folder upload has no live progress bar and its Tk event loop handles the request synchronously.
