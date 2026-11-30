# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Đường dẫn gọi Core bằng token dịch vụ không thể bị một mã trong yêu cầu đẩy sang route khác."""

import pytest
from dx_platform.errors import AppError
from dx_workspace.core_client import check_path


@pytest.mark.parametrize("path", ["/records/abc-123", "/storage/files/9f/content", "/workflow-runs/x_y"])
def test_ordinary_paths_pass(path):
    check_path(path)


@pytest.mark.parametrize(
    "path",
    ["/records/../audit-logs", "/records/./x", "/records/x%2F..%2Faudit-logs", "/records/%2e%2e/x", "/records/x?admin=1",
     "/records/x#y", "/records/x\\..\\y", "/records/x\ny", "records/x"],
)
def test_traversal_query_and_control_characters_are_refused(path):
    with pytest.raises(AppError) as error:
        check_path(path)
    assert error.value.code == "invalid_core_path"
