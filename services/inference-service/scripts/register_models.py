import argparse
from pathlib import Path
import subprocess
import sys

service_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(service_root))
from inference_service.app.worker_models import ModelManifest


def main():
    parser = argparse.ArgumentParser(description='Verify and register inference models in the local Restoration database')
    parser.add_argument('--model-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--project', default='medrestore-lab')
    parser.add_argument('--compose-file', type=Path)
    parser.add_argument('--env-file', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    manifest = ModelManifest(args.model_root, args.manifest, 'cpu')
    versions = {}
    for name, version in manifest.entries:
        if name in versions:
            raise SystemExit(f'Manifest must select one version of {name}')
        versions[name] = version
    if set(versions) != {'DNCNN', 'LIGHT_UNET'}:
        raise SystemExit('Manifest must select DNCNN and LIGHT_UNET')
    for name, version in versions.items():
        print(f'{name}: {version} ({manifest.image_size(name, version)}x{manifest.image_size(name, version)})', flush=True)
    if args.check:
        return
    repo = service_root.parents[1]
    sql = (service_root / 'scripts' / 'register_models.sql').read_text()
    command = ['docker', 'compose', '-p', args.project]
    if args.env_file:
        command.extend(['--env-file', str(args.env_file.resolve())])
    command.extend(['-f', str(args.compose_file.resolve() if args.compose_file else repo / 'compose.yaml'), 'exec', '-T', 'postgres', 'psql', '-U', 'postgres', '-d', 'restoration_db', '-v', 'ON_ERROR_STOP=1', '-v', f"dncnn_version={versions['DNCNN']}", '-v', f"lightunet_version={versions['LIGHT_UNET']}"])
    subprocess.run(command, input=sql, text=True, cwd=repo, check=True)


if __name__ == '__main__':
    main()
