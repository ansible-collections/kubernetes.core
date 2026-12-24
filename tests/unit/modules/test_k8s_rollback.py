from unittest.mock import MagicMock

import pytest
from ansible_collections.kubernetes.core.plugins.modules.k8s_rollback import (
    perform_action,
)


def revision(kind, owner_uid, image, controller=True):
    template = {
        "metadata": {"labels": {"pod-template-hash": "abc"}},
        "spec": {"containers": [{"name": "main", "image": image}]},
    }
    annotations = {
        "deployment.kubernetes.io/revision": "1",
        "deprecated.daemonset.template.generation": "1",
    }
    result = {
        "kind": kind,
        "metadata": {
            "annotations": annotations,
            "ownerReferences": [{"uid": owner_uid, "controller": controller}],
        },
    }
    if kind == "ReplicaSet":
        result["spec"] = {"template": template}
    else:
        result["data"] = {"spec": {"template": template}}
    return result


@pytest.mark.parametrize(
    "kind, revision_kind",
    [("Deployment", "ReplicaSet"), ("DaemonSet", "ControllerRevision")],
)
def test_rollback_uses_only_own_revisions(kind, revision_kind):
    resource = {
        "metadata": {
            "name": "web",
            "uid": "web-uid",
            "generation": 2,
            "annotations": {"deployment.kubernetes.io/revision": "2"},
        },
        "spec": {"selector": {"matchLabels": {"app": "shop", "tier": "front"}}},
    }
    svc = MagicMock()
    svc.module.params = {"kind": kind, "namespace": "default"}
    svc.module.check_mode = True
    svc.find.return_value = {
        "resources": [
            revision(revision_kind, "api-uid", "api:v1"),
            revision(revision_kind, "web-uid", "ref:v1", controller=False),
            revision(revision_kind, "web-uid", "web:v1"),
        ]
    }

    result = perform_action(svc, resource)

    assert svc.find.call_args[0][4] == ["app=shop", "tier=front"]
    if kind == "Deployment":
        template = result["body"][0]["value"]
    else:
        template = result["body"]["spec"]["template"]
    assert template["spec"]["containers"][0]["image"] == "web:v1"
