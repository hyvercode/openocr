"""Preset slip_gaji loads with the expected contract."""

from app.services.presets import PRESET_ORDER, get_preset, list_presets


def test_slip_gaji_preset_exists():
    preset = get_preset("slip_gaji")
    assert preset is not None
    assert preset.id == "slip_gaji"
    assert "net_salary" in preset.target_fields
    assert "deductions" in preset.target_fields
    assert "slip_gaji" in PRESET_ORDER
    assert any(p.id == "slip_gaji" for p in list_presets())


def test_slip_gaji_aliases():
    assert get_preset("payslip").id == "slip_gaji"
    assert get_preset("slipgaji").id == "slip_gaji"
