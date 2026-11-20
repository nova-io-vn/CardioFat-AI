# CardioFat AI

CardioFat AI is a local research application for segmenting and measuring epicardial adipose tissue (EAT) in cardiac CT. It imports DICOM, runs a registered 2D nnU-Net checkpoint, and displays the predicted mask in 2D and 3D. A reviewer can compare the prediction with the original CT, edit a copy, recalculate the volume, and export the result. Clinical accuracy and agreement with complete manual volume measurements remain to be established.

## Quick start on Windows

1. Install **64-bit Python 3.12** and **Git**. Make sure Git is on PATH.
2. Clone the repository, then open its folder in File Explorer.

   ```powershell
   git clone --branch main https://github.com/nova-io-vn/CardioFat-AI.git
   ```

3. Double-click **`start_cardiofat.bat`**. On first launch it creates `.venv` and installs the dependencies from `requirements.txt`. This step needs an internet connection and can take several minutes. Later launches reuse the existing environment.
4. The launcher opens `http://127.0.0.1:8879/` when the server is ready. Keep the terminal open while using the app. Press **Ctrl+C** in that terminal to stop it.

### Where to put DICOM and the optional model

Request access to **Dicom-Originals** from the project owner and download it using the Google Drive link they provide. If it is nested under `Data`, download `Dicom-Originals` itself. Extract it if needed. Create `private-assets` in the repository root and place the downloaded folder inside it.

```text
CardioFat-AI/
|-- start_cardiofat.bat
`-- private-assets/                  # ignored by Git
    |-- Dicom-Originals/
    |   `-- <case folder>/           # contains the DICOM slices
    `-- Models/
        `-- Dataset503/
            `-- Inference/           # optional bundle supplied separately
```

In the viewer, use **Import DICOM** and select the folder containing the slices for **one case**. Select a series after import. The app opens without a model and supports CT viewing and manual ROI work.

For AI segmentation, download the authorized **Dataset503 Inference bundle** if it is available in Drive, or request it from the project owner. Copy the entire `Inference` folder into `private-assets/Models/Dataset503/` and restart the launcher. It registers this bundle automatically. An explicitly set `CARDIOFAT_MODEL_CONFIG` still takes priority. Keep DICOM and model files outside Git tracking.

For the complete folder layout and troubleshooting, see the [Vietnamese installation and user guide](docs/training/CAI_DAT_VA_SU_DUNG.md). See the [GPU guide](docs/training/GPU_USAGE_GUIDE.md) to enable CUDA on a compatible NVIDIA system.

## Use the viewer

1. Choose the folder containing the DICOM slices for one authorized CT study. Import the folder and select a series with valid geometry.
2. Select the registered model and `CUDA` or `CPU`, then run AI segmentation.
3. Compare the original CT with the overlay, inspect the mask slice by slice, and probe HU where needed. The 3D view shows the predicted mask with CT reference planes.
4. Edit a copy of the prediction if needed. Preview the measurement report, then save a revision or export the result.

The application sorts slices by physical position, converts the stored pixels to HU once, and maps the predicted mask back to the source CT grid. EAT volume in milliliters equals the number of foreground voxels multiplied by the three physical spacings in millimeters and divided by 1,000. Window and level change the display only.

See the [viewer guide](docs/training/WEB_BUTTONS_QUICK_GUIDE.md), [review workflow](docs/evaluation/HUMAN_REVIEW_WORKFLOW.md), and [model card](docs/research/MODEL_CARD.md).

## Repository layout

| Directory | Purpose |
| --- | --- |
| `cardiofat/` | DICOM validation, geometry, segmentation, inference, and measurement |
| `backend/` | FastAPI service, case storage, review, and export |
| `clients/` | Web and desktop interfaces |
| `tests/` | Software checks with synthetic fixtures |
| `scripts/`, `experiments/`, `notebooks/` | Data preparation and research workflows |
| `docs/`, `reports/` | [Project documentation](docs/README.md) and technical verification records |

Run the software tests with:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
