# ruff: noqa: F821
# Notebook-cell template: named inputs come from preceding authorized cells, not a standalone CLI.
START_PREPROCESSING = True
if not START_PREPROCESSING:
    raise RuntimeError("Enable after GPU, transfer, checksum and geometry checks")
subprocess.run(["nnUNetv2_plan_and_preprocess", "-d", "502", "--verify_dataset_integrity", "-c", "2d", "-npfp", "2", "-np", "2"], check=True)
preprocessed = Path(os.environ["nnUNet_preprocessed"]) / DATASET_NAME
split_source = raw_target / "splits_final.json"
assert sha256_file(split_source) == "805b068feb0755952e87ef1dcc3baea685014bc03a11616ca879aa38b068e251"
split = json.loads(split_source.read_text())
assert len(split) == 1 and len(split[0]["train"]) == 6 and len(split[0]["val"]) == 2
assert not set(split[0]["train"]) & set(split[0]["val"])
split_target = preprocessed / "splits_final.json"
if split_target.exists() and split_target.read_bytes() != split_source.read_bytes():
    raise RuntimeError("An incompatible split already exists; refuse overwrite")
shutil.copyfile(split_source, split_target)
plans = json.loads((preprocessed / "nnUNetPlans.json").read_text())
print("Inspect configuration before training:", plans["configurations"]["2d"])

print("PREPROCESSING_COMPLETED_FIXED_FOLD0")
