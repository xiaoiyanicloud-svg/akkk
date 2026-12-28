"""停写窗口内备份私有文件，恢复只写新的隔离目录。数据库另按同一时间点备份。"""
import argparse
import hashlib
import json
from pathlib import Path
from shutil import copyfile

AREAS = ("private-ops", "private-sources", "guide-materials", "uploads", "cdn")


def inventory(root):
    files = {}
    for area in AREAS:
        folder = root / area
        if folder.is_symlink() or folder.resolve() != folder:
            raise ValueError("私有目录不能使用链接")
        for file in sorted(folder.rglob("*")):
            if file.is_symlink() or file.resolve() != file:
                raise ValueError("私有目录不能使用链接")
            name = file.relative_to(root).as_posix()
            if name.startswith("private-ops/runtime/") or file.suffix in {".tmp", ".lock"} or not file.is_file():
                continue
            with file.open("rb") as stream:
                files[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    if not files:
        raise ValueError("没有可备份的文件")
    return files


def transfer(source: Path, dest: Path, restore=False):
    source, dest = source.resolve(strict=True), dest.resolve()
    if source == dest or source in dest.parents or dest in source.parents:
        raise ValueError("源与目标必须分开")
    before = inventory(source)
    manifest = "inventory.json"
    if restore and json.loads((source / manifest).read_text(encoding="utf8")) != before:
        raise ValueError("备份文件缺失或已变化")
    dest.mkdir(mode=0o700)
    for name in before:
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        copyfile(source / name, target)
    if inventory(dest) != before or inventory(source) != before:
        raise ValueError("复制不完整或源发生变化，禁止使用该副本")
    if not restore:
        (dest / manifest).write_text(json.dumps(before, sort_keys=True), encoding="utf8")
    return len(before)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("backup", "restore"))
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print("已校验文件数", transfer(args.source, args.destination, args.mode == "restore"))
