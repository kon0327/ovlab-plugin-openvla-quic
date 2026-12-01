"""Each model is an independently packaged, registered integration."""
from email.parser import Parser
import ast
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = {'openvla-quic': ('quic',)}

@pytest.mark.parametrize('name,namespaces', PROJECTS.items())
def test_model_wheel_owns_only_its_model_and_complete_project_assets(tmp_path, name, namespaces):
    original = ROOT
    project = tmp_path / 'project'
    shutil.copytree(original, project, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.egg-info', 'build', 'dist'))
    result = subprocess.run([sys.executable, '-m', 'pip', 'wheel', '--no-deps', '--no-build-isolation',
                             '--disable-pip-version-check', '--wheel-dir', str(tmp_path), str(project)],
                            text=True, capture_output=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    wheel, = tmp_path.glob(f"ovlab_{name.replace('-', '_')}_plugin-*.whl")
    with ZipFile(wheel) as archive:
        members = set(archive.namelist())
        for namespace in namespaces:
            assert f'ovlab_openvla_{namespace}/__init__.py' in members
        for other in {'vanilla', 'lora_merged', 'oft', 'quic', 'common', 'training'} - set(namespaces):
            assert f'ovlab_openvla_{other}/__init__.py' not in members
        assert not any(path.startswith(('ovlab_core/', 'ovlab_benchctl/')) for path in members)
        prefix = f'.data/data/share/ovlab/plugins/{name}/'
        for asset in ('extension.json', 'pyproject.toml', 'setup.py', 'configs/registry/default.yaml',
                      'examples/policy.yaml', 'scripts/install-plugin.sh'):
            assert any(prefix + asset in path for path in members), asset
        metadata_name, = (path for path in members if path.endswith('.dist-info/METADATA'))
        metadata = Parser().parsestr(archive.read(metadata_name).decode())
    assert metadata['Name'] == f'ovlab-{name}-plugin'
    assert metadata['Version'] == json.loads((original / 'extension.json').read_text())['version']
    assert metadata.get_all('Requires-Dist') == ['ovlab-openvla-support==0.2.0']

    installed = tmp_path / 'installed'
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-deps', '--no-compile',
                    '--disable-pip-version-check', '--target', str(installed), str(wheel)],
                   check=True, text=True, capture_output=True)
    script = ("from importlib.metadata import entry_points; "
              f"entry = next(e for e in entry_points(group='ovlab.plugin_projects') if e.name == {name!r}); "
              "print(entry.load()())")
    result = subprocess.run([sys.executable, '-c', script], cwd=tmp_path,
                            env={**os.environ, 'PYTHONPATH': str(installed)},
                            check=True, text=True, capture_output=True)
    assert (Path(result.stdout.strip()) / 'configs/registry/default.yaml').is_file()



def test_shared_library_is_an_explicit_pinned_source():
    manifest = json.loads((ROOT / 'extension.json').read_text())
    source = manifest['sources']['openvla-support']
    assert source['kind'] == 'git' and len(source['commit']) == 40
    assert source['url'] == 'https://github.com/kon0327/ovlab-openvla-support.git'
    for provider in manifest['providers'].values():
        assert 'openvla-support' in provider['control_sources']
    for recipe in manifest['builds'].values():
        assert 'openvla-support' in recipe['sources']
        assert (ROOT / recipe['dockerfile']).is_file()
        assert all((ROOT / lock).is_file() for lock in recipe['locks'])
