"""Sincroniza data/*.json com origin/main por união JSON sem risco de conflito de merge."""

import json
import subprocess
import sys
import time
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILES = (
    "data/status_publicacoes.json",
    "data/historico_videos.json",
    "data/historico_versiculos.json",
    "data/historico_devocionais.json",
    "data/weekly_batch.json",
)


def _run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd, cwd=BASE_DIR, capture_output=True, text=True, encoding="utf-8", check=check
    )


def _read_json(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _merge_json(rel_path: str, remote_val, local_val):
    if local_val is None:
        return remote_val
    if remote_val is None:
        return local_val

    if rel_path == "data/status_publicacoes.json" and isinstance(remote_val, dict) and isinstance(local_val, dict):
        merged = dict(remote_val)
        for k, v in local_val.items():
            if isinstance(v, dict) and isinstance(merged.get(k), dict):
                merged[k] = {**merged[k], **v}
            elif isinstance(v, list) and isinstance(merged.get(k), list):
                merged[k] = sorted(set(merged[k]) | set(v))
            else:
                merged[k] = v
        return merged

    if rel_path.startswith("data/historico_") and isinstance(remote_val, list) and isinstance(local_val, list):
        seen = {json.dumps(x, sort_keys=True, ensure_ascii=False) for x in remote_val}
        merged_list = list(remote_val)
        for item in local_val:
            sig = json.dumps(item, sort_keys=True, ensure_ascii=False)
            if sig not in seen:
                seen.add(sig)
                merged_list.append(item)
        return merged_list

    return local_val


def main() -> None:
    msg = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "chore: atualiza dados e status de publicacao [skip netlify]"
    )
    if "[skip netlify]" not in msg:
        msg = f"{msg} [skip netlify]"

    status = _run(["git", "status", "--porcelain", "--", *DATA_FILES], check=False).stdout.strip()
    if not status:
        print("Sem alteracoes em data/ para commitar.")
        return

    snapshots = {}
    for rel in DATA_FILES:
        p = BASE_DIR / rel
        if p.exists():
            snapshots[rel] = _read_json(p)

    _run(["git", "config", "user.name", "jorgecesar"])
    _run(["git", "config", "user.email", "jorginho_cesar@hotmail.com"])

    has_local_commit = False
    for attempt in range(1, 4):
        if has_local_commit:
            _run(["git", "reset", "--mixed", "HEAD~1"], check=False)
            has_local_commit = False

        # Reverte data/ localmente antes do pull para garantir fast-forward limpo sem conflito
        _run(["git", "checkout", "--", *DATA_FILES], check=False)
        _run(["git", "pull", "--rebase", "--autostash", "origin", "main"])

        for rel, local_val in snapshots.items():
            p = BASE_DIR / rel
            remote_val = _read_json(p)
            merged_val = _merge_json(rel, remote_val, local_val)
            if merged_val is not None:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(
                    json.dumps(merged_val, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                _run(["git", "add", rel])

        diff_cached = _run(["git", "diff", "--cached", "--name-only"], check=False).stdout.strip()
        if not diff_cached:
            print("Dados já sincronizados com origin/main.")
            return

        _run(["git", "commit", "-m", msg])
        has_local_commit = True
        push_res = _run(["git", "push", "origin", "HEAD:main"], check=False)
        if push_res.returncode == 0:
            print(f"[Git Sync] data/ sincronizado com sucesso na tentativa {attempt}.")
            return

        print(
            f"[Git Sync] Tentativa {attempt}/3 falhou ({push_res.stderr.strip()[:160]}); aguardando 4s..."
        )
        time.sleep(4)

    raise RuntimeError("Falha ao sincronizar data/ com origin/main após 3 tentativas.")


if __name__ == "__main__":
    main()
