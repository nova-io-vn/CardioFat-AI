"""Self-contained private overlay review without external resources."""

import base64
import io
import json
from pathlib import Path

import numpy as np
import SimpleITK as sitk
from PIL import Image

from cardiofat.roi.validation import geometries_match


def write_local_review(image: sitk.Image, lower: sitk.Image, uncertain: sitk.Image, path: Path) -> Path:
    """Write a new local CT/overlay HTML; reject mismatched grids and overwrite."""
    if not geometries_match(image, lower) or not geometries_match(image, uncertain):
        raise ValueError("Review masks must share the CT physical grid")
    frames = []
    red = sitk.GetArrayViewFromImage(lower) > 0
    yellow = sitk.GetArrayViewFromImage(uncertain) > 0
    for z, plane in enumerate(sitk.GetArrayViewFromImage(image)):
        gray = (np.clip((plane + 200) / 500, 0, 1) * 255).astype(np.uint8)
        rgba = np.zeros((*plane.shape, 4), dtype=np.uint8)
        rgba[red[z]] = (255, 0, 0, 150)
        rgba[yellow[z]] = (255, 220, 0, 150)
        frame = {}
        for key, array in (("ct", gray), ("overlay", rgba)):
            buffer = io.BytesIO()
            Image.fromarray(array).save(buffer, format="PNG")
            frame[key] = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
        frames.append(frame)
    aspect = image.GetSize()[0] * image.GetSpacing()[0] / (image.GetSize()[1] * image.GetSpacing()[1])
    html = '''<!doctype html><meta charset="utf-8"><title>Private annotation review</title>
<style>body{background:#151b23;color:#eee;font:16px sans-serif;margin:24px}#view{position:relative;width:650px;max-width:90vw}img{width:100%;display:block;aspect-ratio:ASPECT}#over{position:absolute;inset:0}input{margin:10px}</style>
<h1>Private derived annotation review</h1><p>Research labels only. Red: pure-red source pixels. Yellow: mixed red-bearing pixels ignored in training. No clinical validation claim.</p>
<label>Slice<input id="slice" type="range" min="0" value="0"><span id="index"></span></label>
<label>Overlay<input id="visible" type="checkbox" checked></label><label>Opacity<input id="opacity" type="range" min="0" max="100" value="70"></label>
<div id="view"><img id="ct"><img id="over"></div><p>Window [-200,300] HU is display only. Physical pixel aspect retained.</p>
<script>const frames=FRAMES;const s=document.getElementById('slice'),ct=document.getElementById('ct'),over=document.getElementById('over');s.max=frames.length-1;
function draw(){ct.src=frames[s.value].ct;over.src=frames[s.value].overlay;over.style.opacity=document.getElementById('opacity').value/100;over.hidden=!document.getElementById('visible').checked;document.getElementById('index').textContent=(+s.value+1)+' / '+frames.length;}
s.oninput=draw;document.getElementById('opacity').oninput=draw;document.getElementById('visible').onchange=draw;draw();</script>'''
    html = html.replace("FRAMES", json.dumps(frames)).replace("ASPECT", str(aspect))
    with Path(path).open("x", encoding="utf-8") as stream:
        stream.write(html)
    return Path(path)
