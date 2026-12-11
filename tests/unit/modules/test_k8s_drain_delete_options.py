# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

from unittest.mock import MagicMock, patch

import pytest
from ansible_collections.kubernetes.core.plugins.modules.k8s_drain import (
    K8sDrainAnsible,
)


@pytest.mark.parametrize(
    "terminate_grace_period,expected",
    [
        (None, None),
        (0, 0),
        (30, 30),
    ],
)
def test_delete_options_grace_period(terminate_grace_period, expected):
    module = MagicMock()
    module.params = {
        "delete_options": {"terminate_grace_period": terminate_grace_period}
    }

    with patch(
        "ansible_collections.kubernetes.core.plugins.modules.k8s_drain.core_v1_api"
    ):
        drain = K8sDrainAnsible(module, MagicMock())

    if expected is None:
        assert drain._delete_options is None
    else:
        assert drain._delete_options.grace_period_seconds == expected
