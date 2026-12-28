"""cluster_destroy.sh must clean up what Kubernetes created before Terraform runs.

Runs the real script with aws, helm, kubectl and terraform stubbed.
"""
import os
import stat
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / 'cluster' / 'aws' / 'eks' / 'cluster_destroy.sh'

STUB = """#!/usr/bin/env bash
name=$(basename "$0")
echo "$name $*" >> "$OUT/calls"
case "$name $1 $2" in
  "aws eks list-clusters") echo "$CLUSTER_EXISTS" ;;
  "helm list --all-namespaces") printf 'NAME NAMESPACE\\nconsul-release default\\nmy-redis cache\\n' ;;
esac
case "$name $1" in "$FAIL") exit 1 ;; esac
"""


def _run(tmp_path, exists='True', fail='none'):
    for name in ('aws', 'helm', 'kubectl', 'terraform'):
        p = tmp_path / name
        p.write_text(STUB)
        p.chmod(p.stat().st_mode | stat.S_IEXEC)
    env = {**os.environ, 'PATH': f'{tmp_path}:{os.environ["PATH"]}', 'OUT': str(tmp_path),
           'CLUSTER_EXISTS': exists, 'FAIL': fail}
    code = subprocess.run(['bash', SCRIPT.name], cwd=SCRIPT.parent, env=env).returncode
    return code, (tmp_path / 'calls').read_text().splitlines()


def test_kubernetes_resources_go_before_terraform(tmp_path):
    code, calls = _run(tmp_path)
    assert code == 0
    assert calls[2:] == [
        'helm list --all-namespaces',
        'helm uninstall consul-release --namespace default --wait',
        'helm uninstall my-redis --namespace cache --wait',
        'kubectl delete service --all-namespaces --field-selector spec.type=LoadBalancer',
        'kubectl delete pvc --all --all-namespaces',
        'kubectl get pv --output name',
        'terraform destroy -auto-approve',
    ]


def test_a_failed_cleanup_stops_the_destroy(tmp_path):
    code, calls = _run(tmp_path, fail='kubectl delete')
    assert code != 0
    assert not any(c.startswith('terraform') for c in calls)


def test_destroy_can_be_rerun_after_the_cluster_is_gone(tmp_path):
    code, calls = _run(tmp_path, exists='False')
    assert code == 0
    assert [c.split()[0] for c in calls] == ['aws', 'terraform']
