#!/usr/bin/env python3
"""
备份跳转页项目到 GitHub 独立 backup 分支 + 本地打包。

单独使用：
  python3 backup.py --deploy /tmp/ksdeploy
  python3 backup.py --deploy /tmp/ksdeploy --out /workspace/备份_20261212

被 add_video.py 自动调用时传 --quiet。

备份内容：源码(index.html, videos.json) + 二维码(若存在) + 技能包 + 文档
目标分支：backup（与 main 隔离，不影响 Pages 线上页面）
"""
import argparse, os, shutil, subprocess, sys, datetime

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(cmd, cwd=None, env=None, check=False):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if check and r.returncode != 0:
        print("[WARN]", (r.stderr or r.stdout).strip()[:300])
    return r


def gh_env():
    user = run(["gh", "api", "user", "--jq", ".login"]).stdout.strip()
    token = run(["gh", "auth", "token"]).stdout.strip()
    if not user or not token:
        return None, None
    return user, token


def git_push(deploy, user, token, branch, force=True):
    env = dict(os.environ, GH_USER=user, GH_TOKEN=token)
    cmd = ["git", "-c",
           "credential.helper=!f() { echo username=$GH_USER; echo password=$GH_TOKEN; }; f",
           "push"]
    if force:
        cmd.append("-f")
    cmd += ["origin", branch]
    return run(cmd, cwd=deploy, env=env)


def backup(deploy, out=None, quiet=False):
    log = (lambda *a: None) if quiet else print
    today = datetime.date.today().strftime("%Y%m%d")
    out = out or os.path.join("/workspace", "备份_" + today)

    # ---------- 1. 组织本地备份目录 ----------
    if os.path.isdir(out):
        shutil.rmtree(out)
    for sub in ("源码", "二维码", "技能", "文档"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)

    for f in ("index.html", "videos.json"):
        src = os.path.join(deploy, f)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(out, "源码", f))

    qr_dir = "/workspace/二维码"
    n_qr = 0
    if os.path.isdir(qr_dir):
        for f in os.listdir(qr_dir):
            shutil.copy2(os.path.join(qr_dir, f), os.path.join(out, "二维码", f))
            n_qr += 1

    for item in os.listdir(SKILL_DIR):
        if item == "scripts":
            os.makedirs(os.path.join(out, "技能", "scripts"), exist_ok=True)
            for s in os.listdir(os.path.join(SKILL_DIR, "scripts")):
                if s.endswith(".py"):
                    shutil.copy2(os.path.join(SKILL_DIR, "scripts", s),
                                 os.path.join(out, "技能", "scripts", s))
        elif item != "__pycache__":
            s = os.path.join(SKILL_DIR, item)
            d = os.path.join(out, "技能", item)
            shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy2(s, d)

    doc = "/workspace/使用说明.md"
    if os.path.exists(doc):
        shutil.copy2(doc, os.path.join(out, "文档", "使用说明.md"))

    log("本地备份: %s (%d 张二维码)" % (out, n_qr))

    # ---------- 2. 推送到 GitHub backup 分支 ----------
    user, token = gh_env()
    if not user:
        log("[跳过] 未登录 GitHub，仅完成本地备份")
        return out

    repo_root = deploy
    cur_branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=repo_root).stdout.strip()

    # 用 worktree 避免污染主工作区
    wt = "/tmp/ksbackup_wt"
    if os.path.isdir(wt):
        shutil.rmtree(wt)
    run(["git", "worktree", "prune"], cwd=repo_root)

    has_backup = "backup" in run(["git", "branch", "-a"], cwd=repo_root).stdout
    if has_backup:
        run(["git", "worktree", "add", "-B", "backup", wt, "origin/backup"], cwd=repo_root)
        if not os.path.isdir(wt):
            run(["git", "worktree", "add", "-B", "backup", wt], cwd=repo_root)
    else:
        run(["git", "worktree", "add", "--detach", wt], cwd=repo_root)
        run(["git", "checkout", "--orphan", "backup"], cwd=wt)

    if os.path.isdir(wt):
        # 清空并写入备份内容
        for item in os.listdir(wt):
            if item == ".git":
                continue
            p = os.path.join(wt, item)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
        for item in os.listdir(out):
            s = os.path.join(out, item)
            d = os.path.join(wt, item)
            shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy2(s, d)

        run(["git", "add", "-A"], cwd=wt)
        run(["git", "-c", "user.name=wb-backup", "-c", "user.email=backup@local",
             "commit", "-m", "backup: %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M")],
            cwd=wt)
        r = git_push(wt, user, token, "backup")
        if r.returncode == 0:
            log("已推送 GitHub backup 分支")
        else:
            log("[WARN] 推送失败:", (r.stderr or r.stdout).strip()[:200])

        run(["git", "worktree", "remove", "--force", wt], cwd=repo_root)
    else:
        log("[WARN] worktree 创建失败，跳过远程备份")

    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deploy", required=True)
    ap.add_argument("--out")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    p = backup(a.deploy, a.out, a.quiet)
    if not a.quiet:
        print("完成:", p)


if __name__ == "__main__":
    main()
