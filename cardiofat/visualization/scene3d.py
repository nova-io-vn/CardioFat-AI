"""Bounded 3D previews on the original LPS grid; never used for measurement."""
from __future__ import annotations

import base64
from itertools import product

import numpy as np
import SimpleITK as sitk
from skimage.measure import marching_cubes

from cardiofat.segmentation.volume import measure_mask_volume


def _pack(values: np.ndarray, dtype: str) -> str:
    return base64.b64encode(np.asarray(values, dtype=dtype).tobytes()).decode("ascii")


def _physical(points_xyz: np.ndarray, image: sitk.Image) -> np.ndarray:
    direction = np.asarray(image.GetDirection()).reshape(3, 3)
    return np.asarray(image.GetOrigin()) + (points_xyz * image.GetSpacing()) @ direction.T


def _mesh(mask: sitk.Image, image: sitk.Image, max_faces: int) -> dict:
    values = sitk.GetArrayViewFromImage(mask)
    occupied = [np.flatnonzero(np.any(values, axis=tuple(i for i in range(3) if i != axis)))
                for axis in range(3)]
    if not len(occupied[0]):
        return {"kind": "predicted_fat", "vertices": 0, "faces": 0, "empty": True,
                "positions_b64": "", "normals_b64": "", "indices_b64": "", "display_step_size": 1}
    lower = np.array([axis.min() for axis in occupied])
    upper = np.array([axis.max() + 1 for axis in occupied])
    crop = values[tuple(slice(a, b) for a, b in zip(lower, upper, strict=True))]
    padded = np.pad(crop, 1).astype(np.uint8)
    for step in (1, 2, 4, 8):
        try:
            vertices, faces, normals, _ = marching_cubes(padded, level=.5, step_size=step,
                                                        allow_degenerate=False)
        except (ValueError, RuntimeError) as exc:
            raise ValueError("Cannot create a bounded 3D preview; use the authoritative 2D mask") from exc
        if len(faces) <= max_faces:
            break
    else:
        raise ValueError("3D preview exceeds the display face budget; use 2D review")
    points_xyz = (vertices + lower - 1)[:, ::-1]
    physical = _physical(points_xyz, image)
    direction = np.asarray(image.GetDirection()).reshape(3, 3)
    physical_normals = (normals[:, ::-1] / image.GetSpacing()) @ direction.T
    physical_normals /= np.maximum(np.linalg.norm(physical_normals, axis=1, keepdims=True), 1e-12)
    return {"kind": "predicted_fat", "vertices": len(vertices), "faces": len(faces), "empty": False,
            "positions_b64": _pack(physical, "<f4"), "normals_b64": _pack(physical_normals, "<f4"),
            "indices_b64": _pack(faces, "<u4"), "display_step_size": step}


def _plane(image: sitk.Image, values: np.ndarray, axis: int, index: int,
           level: float, width: float) -> dict:
    # Sample only for display, with every point explicitly mapped to its source voxel.
    axes = [i for i in range(3) if i != axis]
    size = image.GetSize()
    a = np.unique(np.linspace(0, size[axes[0]] - 1, min(64, size[axes[0]])).astype(int))
    b = np.unique(np.linspace(0, size[axes[1]] - 1, min(64, size[axes[1]])).astype(int))
    aa, bb = np.meshgrid(a, b)
    indices = np.zeros((*aa.shape, 3), dtype=int)
    indices[..., axis] = index
    indices[..., axes[0]], indices[..., axes[1]] = aa, bb
    hu = values[indices[..., 2], indices[..., 1], indices[..., 0]]
    gray = np.clip((hu.astype(float) - (level - width / 2)) / width, 0, 1)
    rows, columns = aa.shape
    cells = np.arange(rows * columns).reshape(rows, columns)[:-1, :-1].ravel()
    faces = np.concatenate((np.stack((cells, cells + 1, cells + columns), axis=1),
                            np.stack((cells + 1, cells + columns + 1, cells + columns), axis=1)))
    return {"axis": "xyz"[axis], "index": index, "vertices": indices.size // 3,
            "faces": len(faces), "positions_b64": _pack(_physical(indices.reshape(-1, 3), image), "<f4"),
            "gray_b64": _pack(np.rint(gray.ravel() * 255), "u1"), "indices_b64": _pack(faces, "<u4")}


def build_scene(image: sitk.Image, mask: sitk.Image, *, slice_index: int | None = None,
                window_level: float = 50, window_width: float = 350,
                max_faces: int = 150_000) -> dict:
    """Return a binary fat surface and three CT planes in physical LPS millimetres.

    Coarse surfaces are explicitly marked display-only; volume always comes from
    the original mask grid, never from the surface or sampled reference planes.
    """
    measurement = measure_mask_volume(mask, image)
    if measurement.status != "VALID":
        raise ValueError("3D display requires a binary mask on the validated CT physical grid")
    if not np.isfinite([window_level, window_width]).all() or not 1 <= window_width <= 10000 or abs(window_level) > 10000:
        raise ValueError("Invalid display Window/Level")
    if not 100 <= max_faces <= 150_000:
        raise ValueError("Invalid display face budget")
    size = image.GetSize()
    if min(size) < 2:
        raise ValueError("3D reference planes require at least two voxels on each axis")
    z = (size[2] - 1) // 2 if slice_index is None else slice_index
    if not 0 <= z < size[2]:
        raise ValueError("Slice index is outside the source volume")
    mesh = _mesh(mask, image, max_faces)
    corners = _physical(np.array(list(product(*[(-.5, length - .5) for length in size]))), image)
    values = sitk.GetArrayViewFromImage(image)
    if image.GetNumberOfComponentsPerPixel() != 1 or not np.isfinite(values).all():
        raise ValueError("3D CT reference requires finite scalar HU values")
    warnings = ["CT reference planes are not a segmented heart; no heart mask is available."]
    if mesh["display_step_size"] > 1:
        warnings.append("Coarse display surface may omit small components. Review the original mask in 2D.")
    return {"format": "cardiofat-scene3d-v1", "encoding": "base64-little-endian",
            "coordinate_system": "LPS", "units": "mm", "dimensions_xyz": list(size),
            "spacing_xyz_mm": list(image.GetSpacing()), "origin_lps_mm": list(image.GetOrigin()),
            "direction_lps": list(image.GetDirection()),
            "bounds_lps_mm": [corners.min(axis=0).tolist(), corners.max(axis=0).tolist()],
            "mesh": mesh, "reference_planes": [_plane(image, values, axis, index, window_level, window_width)
                for axis, index in enumerate(((size[0] - 1) // 2, (size[1] - 1) // 2, z))],
            "measurement_source": "ORIGINAL_BINARY_VOXEL_GRID", "volume_ml": measurement.volume_ml,
            "voxel_count": measurement.voxel_count, "heart_mask_available": False,
            "display_only": True, "clinical_status": "NOT_VALIDATED", "warnings": warnings}
