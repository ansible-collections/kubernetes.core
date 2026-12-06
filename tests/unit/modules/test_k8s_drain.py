# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

from types import SimpleNamespace

import pytest
from ansible_collections.kubernetes.core.plugins.modules.k8s_drain import filter_pods


def make_pod(name, owner_kind=None, empty_dir=False):
    owner_references = None
    if owner_kind:
        owner_references = [SimpleNamespace(kind=owner_kind)]
    volumes = None
    if empty_dir:
        volumes = [SimpleNamespace(empty_dir=SimpleNamespace(medium=None))]
    return SimpleNamespace(
        metadata=SimpleNamespace(
            annotations=None,
            namespace="ns",
            name=name,
            owner_references=owner_references,
        ),
        status=SimpleNamespace(phase="Running"),
        spec=SimpleNamespace(volumes=volumes),
    )


@pytest.mark.parametrize(
    "force,delete_emptydir_data,expected_errors",
    [
        (False, False, 2),
        (True, False, 1),
        (False, True, 1),
    ],
)
def test_filter_pods_unmanaged_with_local_storage_needs_both_options(
    force, delete_emptydir_data, expected_errors
):
    pods = [make_pod("bare", empty_dir=True)]

    to_delete, warnings, errors, info = filter_pods(
        pods, force, False, delete_emptydir_data
    )

    # The module fails without deleting anything when errors are returned.
    assert len(errors) == expected_errors


def test_filter_pods_unmanaged_with_local_storage_deleted_once():
    pods = [
        make_pod("bare", empty_dir=True),
        make_pod("bare-no-volume"),
        make_pod("managed", owner_kind="ReplicaSet", empty_dir=True),
        make_pod("managed-no-volume", owner_kind="ReplicaSet"),
    ]

    to_delete, warnings, errors, info = filter_pods(pods, True, False, True)

    assert errors == []
    assert sorted(to_delete) == [
        ("ns", "bare"),
        ("ns", "bare-no-volume"),
        ("ns", "managed"),
        ("ns", "managed-no-volume"),
    ]
