"""Kafka's external listener and Consul's load balancers must not be open to the whole internet.

Runs the real provision scripts with helm, kubectl and curl stubbed, and checks
that each LoadBalancer they create is limited to the operator's own IP.
"""
import os
import stat
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPONENTS = ROOT / 'cluster' / 'components'
OPERATOR_IP = '203.0.113.7'

STUB = """#!/usr/bin/env bash
name=$(basename "$0")
echo "$name $*" >> "$OUT/calls"
if [ "$name" = curl ]; then echo {ip}; fi
if [ "$name" = kubectl ] && [ "$1" = apply ]; then cat > "$OUT/applied.yaml"; fi
if [ "$name" = helm ] && [ "$1" = install ]; then
  while [ $# -gt 0 ]; do
    if [ "$1" = --values ] || [ "$1" = -f ]; then cat "$2" >> "$OUT/values.yaml"; fi
    shift
  done
fi
""".format(ip=OPERATOR_IP)


def _run(script, tmp_path):
    bin_dir = tmp_path / 'bin'
    bin_dir.mkdir()
    for name in ('helm', 'kubectl', 'curl'):
        p = bin_dir / name
        p.write_text(STUB)
        p.chmod(p.stat().st_mode | stat.S_IEXEC)
    env = {**os.environ, 'PATH': f'{bin_dir}:{os.environ["PATH"]}', 'OUT': str(tmp_path)}
    env.pop('ALLOWED_CIDR', None)
    subprocess.run(['bash', script.name], cwd=script.parent, env=env, check=True)


def test_kafka_external_listener_limited_to_operator_ip(tmp_path):
    _run(COMPONENTS / 'kafka' / 'kafka_cluster_provision.sh', tmp_path)
    kafka = yaml.safe_load((tmp_path / 'applied.yaml').read_text())
    lbs = [l for l in kafka['spec']['kafka']['listeners'] if l['type'] == 'loadbalancer']
    assert lbs, 'external listener is still expected for the README flow'
    for listener in lbs:
        ranges = (listener.get('configuration') or {}).get('loadBalancerSourceRanges')
        assert ranges == [f'{OPERATOR_IP}/32'], listener


def test_consul_ui_limited_to_operator_ip(tmp_path):
    _run(COMPONENTS / 'consul' / 'install_consul.sh', tmp_path)
    values = yaml.safe_load((tmp_path / 'values.yaml').read_text())
    service = values['ui']['service']
    assert service['type'] == 'LoadBalancer'
    spec = yaml.safe_load(service.get('additionalSpec') or '{}')
    assert spec.get('loadBalancerSourceRanges') == [f'{OPERATOR_IP}/32'], service


def test_consul_mesh_gateway_limited_to_operator_ip(tmp_path):
    """The chart gives the mesh gateway a LoadBalancer service unless told otherwise."""
    _run(COMPONENTS / 'consul' / 'install_consul.sh', tmp_path)
    values = yaml.safe_load((tmp_path / 'values.yaml').read_text())
    assert values['meshGateway']['enabled']
    spec = yaml.safe_load(values['meshGateway']['service']['additionalSpec'])
    assert spec == {'loadBalancerSourceRanges': [f'{OPERATOR_IP}/32']}


def test_raw_values_fail_closed():
    """Applied by hand without the script, the placeholder is not a valid CIDR."""
    kafka = yaml.safe_load((COMPONENTS / 'kafka' / 'kafka-values.yaml').read_text())
    ext = [l for l in kafka['spec']['kafka']['listeners'] if l['type'] == 'loadbalancer'][0]
    assert ext['configuration']['loadBalancerSourceRanges'] == ['__ALLOWED_CIDR__']
