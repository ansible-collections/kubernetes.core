# -*- coding: utf-8 -*-
# Copyright: (c) 2026, Ansible Project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

import pytest
from ansible_collections.kubernetes.core.plugins.modules.helm import default_check

CHART_INFO = {"name": "test-chart", "version": "0.1.0", "appVersion": "1.0"}

BASE = "image:\n  repository: nginx\n  tag: '1'\nports: [80]\n"
OVERRIDE = "image:\n  tag: '2'\nports: [8080]\n"


@pytest.fixture
def values_files(tmp_path):
    paths = []
    for name, content in (("base.yml", BASE), ("override.yml", OVERRIDE)):
        path = tmp_path / name
        path.write_text(content)
        paths.append(str(path))
    return paths


def would_change(deployed, values=None, values_files=None):
    release_status = {
        "chart": "test-chart-0.1.0",
        "app_version": "1.0",
        "values": deployed,
    }
    return default_check(release_status, CHART_INFO, values or {}, values_files)


def test_release_values_only():
    assert not would_change({"replicas": 1}, {"replicas": 1})
    assert would_change({"replicas": 1}, {"replicas": 2})


def test_values_files_are_merged_like_helm(values_files):
    deployed = {"image": {"repository": "nginx", "tag": "2"}, "ports": [8080]}

    assert not would_change(deployed, values_files=values_files)


def test_release_values_are_merged_on_top_of_values_files(values_files):
    deployed = {"image": {"repository": "nginx", "tag": "3"}, "ports": [80]}

    assert not would_change(deployed, {"image": {"tag": "3"}}, values_files[:1])


def test_new_release_values_are_detected_with_values_files(values_files):
    deployed = {"image": {"repository": "nginx", "tag": "1"}, "ports": [80]}

    assert would_change(deployed, {"image": {"tag": "3"}}, values_files[:1])
