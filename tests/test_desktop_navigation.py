"""Desktop control logic on synthetic state; these are not visual GUI tests."""

from types import SimpleNamespace

from clients.desktop.app import CardioFatDesktop


class Value:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


def desktop():
    app = CardioFatDesktop.__new__(CardioFatDesktop)
    app.series_id, app.z, app.depth, app.dirty = "synthetic", 2, 5, False
    app.slice_slider = Value(2)
    app.probe_text = Value("")
    app.zoom, app.window_width, app.window_level = Value("100%"), Value("1500"), Value("-500")
    app.render = lambda: None
    return app


def test_desktop_wheel_and_clamped_navigation():
    app = desktop()
    app.on_wheel(SimpleNamespace(delta=120, state=0))
    assert app.slice_slider.get() == 3
    app.navigate_slice(99)
    assert app.slice_slider.get() == 4
    app.dirty = True
    app.navigate_slice(0)
    assert app.slice_slider.get() == 4


def test_desktop_control_wheel_does_not_change_slice():
    app = desktop()
    app.on_wheel(SimpleNamespace(delta=120, state=4))
    assert app.zoom.get() == "112.0%"
    assert app.slice_slider.get() == 2


def test_desktop_window_drag_changes_display_parameters_only():
    app = desktop()
    app.start_window_drag(SimpleNamespace(x=10, y=10))
    app.drag_window(SimpleNamespace(x=20, y=15))
    assert float(app.window_width.get()) == 1540
    assert float(app.window_level.get()) == -520
