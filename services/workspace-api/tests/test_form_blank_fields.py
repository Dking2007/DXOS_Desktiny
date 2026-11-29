# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""A blank optional date or choice is "not provided", not an invalid value.

The web form starts text-like fields at "" (apps/shared/src/forms.ts), so a person who leaves
"Ngày ban hành" empty sends "". That used to fail with "'' is not a 'date'" and the dossier
could not be created at all.
"""

from types import SimpleNamespace

import pytest
from dx_platform.errors import AppError
from dx_workspace.schemas import validate_payload

FORM = SimpleNamespace(
    fields=[
        {"key": "trich_yeu", "label": "Trích yếu", "type": "text", "required": True},
        {"key": "loai", "label": "Loại", "type": "select", "required": True, "options": ["Công văn", "Tờ trình"]},
        {"key": "do_khan", "label": "Độ khẩn", "type": "select", "options": ["Thường", "Khẩn"]},
        {"key": "ngay", "label": "Ngày ban hành", "type": "date"},
        {"key": "ghi_chu", "label": "Ghi chú", "type": "text"},
    ]
)


def test_blank_optional_date_and_choice_are_left_out():
    payload = {"trich_yeu": "V/v A", "loai": "Công văn", "do_khan": "", "ngay": "", "ghi_chu": ""}
    stored = validate_payload(FORM, payload)
    assert "ngay" not in stored and "do_khan" not in stored
    assert stored["ghi_chu"] == ""  # free text keeps what was typed, even nothing


def test_a_filled_date_is_still_checked():
    with pytest.raises(AppError) as error:
        validate_payload(FORM, {"trich_yeu": "V/v A", "loai": "Công văn", "ngay": "29/11/2026"})
    assert "ngay" in error.value.detail


def test_a_blank_required_choice_still_fails_as_required():
    with pytest.raises(AppError) as error:
        validate_payload(FORM, {"trich_yeu": "V/v A", "loai": ""})
    assert "loai: là bắt buộc" in error.value.detail
