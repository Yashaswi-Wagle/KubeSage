"""Tests for the scaling code. No cluster, Docker or Prometheus needed."""
import importlib
import json
import subprocess
import sys
import time
import types
from collections import deque

import pytest

import apply
import controller
from scaler import pods_needed


@pytest.mark.parametrize("rps, pods", [(0, 1), (35, 1), (36, 2), (70, 2), (71, 3), (175, 5), (9999, 5)])
def test_pods_needed(rps, pods):
    assert pods_needed(rps) == pods


@pytest.mark.parametrize("pods", [0, 6, 100])
def test_scale_refuses_out_of_range(monkeypatch, pods):
    calls = []
    monkeypatch.setattr(apply.subprocess, "run", lambda *a, **k: calls.append(a))
    apply.scale(pods)
    assert calls == []


def read(monkeypatch, tmp_path, text):
    (tmp_path / "data").mkdir(exist_ok=True)
    (tmp_path / "data" / "decision.json").write_text(text)
    monkeypatch.chdir(tmp_path)
    return controller.read_decision()


def test_fresh_decision_is_accepted(monkeypatch, tmp_path):
    text = json.dumps({"time": time.time(), "pods": 3})
    assert read(monkeypatch, tmp_path, text)["pods"] == 3


@pytest.mark.parametrize("age, pods", [
    (60, 2), (-60, 2),                                  # too old, future
    (0, 0), (0, 6), (0, True), (0, 2.0), (0, "3"),      # bad pod counts
])
def test_bad_decision_is_rejected(monkeypatch, tmp_path, age, pods):
    text = json.dumps({"time": time.time() - age, "pods": pods})
    assert read(monkeypatch, tmp_path, text) is None


@pytest.mark.parametrize("text", ["", '{"time":', "[1]", "null", '{"pods": 2}', '{"time": "x", "pods": 2}'])
def test_broken_file_is_rejected(monkeypatch, tmp_path, text):
    assert read(monkeypatch, tmp_path, text) is None


class FakeClock:
    """Replaces time inside the controller; writes decisions at chosen steps."""

    def __init__(self, decisions, steps=12):
        self.now, self.step, self.steps, self.decisions = 1000.0, 0, steps, decisions

    def time(self):
        return self.now

    monotonic = time

    def strftime(self, _):
        return "00:00:00"

    def sleep(self, seconds):
        self.step += 1
        self.now += seconds
        if self.step in self.decisions:
            with open("data/decision.json", "w") as file:
                json.dump({"time": self.now, "pods": self.decisions[self.step]}, file)
        if self.step >= self.steps:
            raise KeyboardInterrupt


def run_controller(monkeypatch, tmp_path, decisions, scale=None):
    calls = []
    (tmp_path / "data").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(controller, "time", FakeClock(decisions))
    monkeypatch.setattr(controller, "hpa_on", lambda: calls.append("hpa_on"))
    monkeypatch.setattr(controller, "hpa_off", lambda: calls.append("hpa_off"))
    monkeypatch.setattr(controller, "scale", scale or calls.append)
    return calls


def test_takes_over_then_hands_back(monkeypatch, tmp_path):
    calls = run_controller(monkeypatch, tmp_path, {1: 2, 2: 3})
    controller.main()
    # the last hpa_on is the safety restore on exit
    assert calls == ["hpa_on", "hpa_off", 2, 3, "hpa_on", "hpa_on"]


def test_invalid_decision_never_removes_hpa(monkeypatch, tmp_path):
    calls = run_controller(monkeypatch, tmp_path, {1: 100, 2: 0})
    controller.main()
    assert "hpa_off" not in calls


def test_hpa_restored_if_kubectl_fails(monkeypatch, tmp_path):
    def broken_scale(_):
        raise subprocess.CalledProcessError(1, "kubectl")

    calls = run_controller(monkeypatch, tmp_path, {1: 2}, scale=broken_scale)
    controller.main()   # must keep running, not crash
    # start, take over, restore after the error, restore on exit
    assert calls == ["hpa_on", "hpa_off", "hpa_on", "hpa_on"]


def test_scale_down_waits_60_seconds(monkeypatch):
    # live.py needs pandas and XGBoost, which this test does not use
    for module, name in (("pandas", "DataFrame"), ("xgboost", "XGBRegressor")):
        fake = types.ModuleType(module)
        setattr(fake, name, None)
        monkeypatch.setitem(sys.modules, module, fake)
    monkeypatch.delitem(sys.modules, "live", raising=False)
    live = importlib.import_module("live")
    history = deque()
    results = [live.smoothed_pods(history, t, p) for t, p in [(0, 3), (30, 1), (60, 1), (500, 2)]]
    sys.modules.pop("live")
    assert results == [3, 3, 1, 2]


def test_restart_holds_current_pods(monkeypatch, tmp_path):
    for module, name in (("pandas", "DataFrame"), ("xgboost", "XGBRegressor")):
        fake = types.ModuleType(module)
        setattr(fake, name, None)
        monkeypatch.setitem(sys.modules, module, fake)
    monkeypatch.delitem(sys.modules, "live", raising=False)
    live = importlib.import_module("live")
    (tmp_path / "data").mkdir()
    monkeypatch.chdir(tmp_path)
    clock = [1000]
    monkeypatch.setattr(live, "time", types.SimpleNamespace(time=lambda: clock[0]))
    traffic = {}

    def fake_recent(query, end):
        value = 3.0 if "replicas" in query else 10.0   # 3 pods, little traffic
        traffic[end] = value
        return {end: value}

    monkeypatch.setattr(live, "recent", fake_recent)
    suggestions = []
    for now in (1000, 1030, 1060):
        clock[0] = now
        live.decide(model=None)
        suggestions.append(json.loads((tmp_path / "data" / "decision.json").read_text())["pods"])
    sys.modules.pop("live")
    assert suggestions == [3, 3, 1]
