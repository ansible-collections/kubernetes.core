# -*- coding: utf-8 -*-
# Copyright: (c) 2026, Ansible Project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

from unittest.mock import Mock

import pytest
from ansible.module_utils.common.arg_spec import ArgumentSpecValidator
from ansible_collections.kubernetes.core.plugins.module_utils.k8s.runner import validate
from ansible_collections.kubernetes.core.plugins.modules import k8s


class _FailJsonCalled(Exception):
    pass


def _validate_k8s_args(params):
    validator = ArgumentSpecValidator(k8s.argspec())
    result = validator.validate(params)
    assert result.error_messages == []
    return result.validated_parameters


def test_validate_fail_on_error_default_when_env_unset(monkeypatch):
    monkeypatch.delenv("K8S_VALIDATE_FAIL_ON_ERROR", raising=False)

    validated = _validate_k8s_args({"validate": {}})
    assert validated["validate"]["fail_on_error"] is None
    assert validated["validate"]["strict"] is True


@pytest.mark.parametrize(
    "env_value,expected",
    [
        ("true", True),
        ("True", True),
        ("1", True),
        ("yes", True),
        ("false", False),
        ("False", False),
        ("0", False),
        ("no", False),
    ],
)
def test_validate_fail_on_error_from_env(monkeypatch, env_value, expected):
    monkeypatch.setenv("K8S_VALIDATE_FAIL_ON_ERROR", env_value)

    validated = _validate_k8s_args({"validate": {}})
    assert validated["validate"]["fail_on_error"] is expected


@pytest.mark.parametrize(
    "env_value,explicit_value",
    [
        ("true", False),
        ("false", True),
    ],
)
def test_validate_fail_on_error_explicit_overrides_env(
    monkeypatch, env_value, explicit_value
):
    monkeypatch.setenv("K8S_VALIDATE_FAIL_ON_ERROR", env_value)

    validated = _validate_k8s_args({"validate": {"fail_on_error": explicit_value}})
    assert validated["validate"]["fail_on_error"] is explicit_value


def test_validate_omitted_remains_none_when_env_set(monkeypatch):
    monkeypatch.setenv("K8S_VALIDATE_FAIL_ON_ERROR", "true")

    validated = _validate_k8s_args({})
    assert validated["validate"] is None


@pytest.mark.parametrize("env_value", ["", "invalid", "2"])
def test_validate_fail_on_error_invalid_env_value(monkeypatch, env_value):
    monkeypatch.setenv("K8S_VALIDATE_FAIL_ON_ERROR", env_value)

    validator = ArgumentSpecValidator(k8s.argspec())
    result = validator.validate({"validate": {}})
    assert any("fail_on_error" in msg for msg in result.error_messages)


def test_runner_validate_fails_when_fail_on_error_set_via_env(monkeypatch):
    monkeypatch.setenv("K8S_VALIDATE_FAIL_ON_ERROR", "true")
    validated = _validate_k8s_args({"validate": {}})

    client = Mock()
    client.validate.return_value = ([], ["'extra' was unexpected"])

    module = Mock()
    module.params = validated
    module.fail_json.side_effect = _FailJsonCalled

    resource = {"kind": "ConfigMap", "metadata": {"name": "testmap"}}
    with pytest.raises(_FailJsonCalled):
        validate(client, module, resource)

    module.fail_json.assert_called_once_with(
        msg="ConfigMap testmap: 'extra' was unexpected"
    )


def test_runner_validate_warns_when_fail_on_error_false_via_env(monkeypatch):
    monkeypatch.setenv("K8S_VALIDATE_FAIL_ON_ERROR", "false")
    validated = _validate_k8s_args({"validate": {}})

    client = Mock()
    client.validate.return_value = (["minor warning"], ["'extra' was unexpected"])

    module = Mock()
    module.params = validated

    resource = {"kind": "ConfigMap", "metadata": {"name": "testmap"}}
    warnings = validate(client, module, resource)

    module.fail_json.assert_not_called()
    assert warnings == [
        "ConfigMap testmap: minor warning",
        "ConfigMap testmap: 'extra' was unexpected",
    ]
