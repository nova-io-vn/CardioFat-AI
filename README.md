# CardioFat AI

CardioFat AI is a local research application for segmenting and measuring epicardial adipose tissue (EAT) in cardiac CT. It imports DICOM, runs a registered 2D nnU-Net checkpoint, and displays the predicted mask in 2D and 3D. A reviewer can compare the prediction with the original CT, edit a copy, recalculate the volume, and export the result. Clinical accuracy and agreement with complete manual volume measurements remain to be established.

## Windows setup

Use 64-bit Python 3.12, Git, PowerShell, and a current browser. Git is required to install the pinned nnU-Net revision. From PowerShell:

```powershell
git clone -b feature/ai https://github.com/nova-io-vn/CardioFat-AI.git
cd CardioFat-AI
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_cardiofat.py --check
```

Reuse the existing `.venv` if it already uses Python 3.12. The single `requirements.txt` installs the application, inference adapter, and test tools. It works without the private checkpoint for CT viewing and manual review.

### Optional NVIDIA GPU

On Windows with a compatible NVIDIA GPU and driver, run the command below **before** `pip install -r requirements.txt` on a new environment, or after setup to change an existing environment to the CUDA build. This uses the same PyTorch and torchvision versions as the requirements file.

```powershell
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cu130 torch==2.14.1+cu130 torchvision==0.29.1+cu130
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

Select `CUDA` in the viewer when the check prints `True`. `CPU` is available on a compatible installation. See the [GPU setup and troubleshooting guide](docs/training/GPU_USAGE_GUIDE.md).

## Request access to the data and model bundle

Open the [restricted CardioFat AI bundle on Google Drive](https://drive.google.com/file/d/1OASVSecUIn_vXmZDQsKywNjcuVkIDH9i/view?usp=drive_link). Sign in with the account you will use for the project and choose **Request access** if prompted. The bundle owner must approve your request. After approval, download and extract it outside the Git repository. It contains `Data`, `Models`, and `Reports`. Use approved storage for medical data and avoid syncing it to public or shared repositories.

## Register the model and start the application

The downloaded Dataset503 inference bundle includes a configuration template. Keep the manifest, checkpoint, `plans.json`, and `dataset.json` in their original relative paths. Set the first path below to your extracted bundle folder. The example writes a local registration file beside the template.

```powershell
$assets = 'D:\CardioFatAI_Drive_Backup'
$modelRoot = (Resolve-Path (Join-Path $assets 'Models\Dataset503\Inference')).Path
$config = Get-Content (Join-Path $modelRoot 'model_config.example.json') -Raw | ConvertFrom-Json
$config.artifact_root = $modelRoot
$env:CARDIOFAT_MODEL_CONFIG = Join-Path $modelRoot 'model_config.local.json'
[System.IO.File]::WriteAllText($env:CARDIOFAT_MODEL_CONFIG, ($config | ConvertTo-Json -Depth 10))
.\start_cardiofat.bat
```

The launcher opens `http://127.0.0.1:8879`. Keep the terminal open while using the app. `Ctrl+C` stops the server. If a server was already running, stop it and start it again to load the new configuration. For PyCharm, select `.venv\Scripts\python.exe`, set `CARDIOFAT_MODEL_CONFIG` in the run configuration, and run `run_cardiofat.py` from the repository root. See [local storage and backup](docs/data/STORAGE_AND_BACKUP.md) for the model layout and `CARDIOFAT_STORAGE_DIR`.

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
