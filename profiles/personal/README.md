# Profile `personal`

Hồ sơ Claude Code toàn cục (`~/.claude`) cho máy cá nhân. Nguồn chân lý cho skill, chế độ hiển thị skill,
tuỳ chọn settings và hướng dẫn toàn cục. Mọi skill nay nằm trong repo này (13 skill giao diện đã viết lại độc lập, 2026-11-28), nên máy mới không cần repo riêng để có đủ skill.
Chỉ memory dự án còn ở repo riêng; `--private DIR` hoặc `MAH_PRIVATE_DIR` là tuỳ chọn, dùng khi cần skill riêng chưa rõ giấy phép.

| File | Vai trò |
|---|---|
| `CLAUDE.md`, `RTK.md` | Hướng dẫn toàn cục. Đã có bản khác thì chỉ báo lệch; `--force-docs` để thay (có sao lưu). |
| `settings.json` | Các khoá profile quản trong `~/.claude/settings.json` (model, effort, theme, `skillOverrides`...). Khoá khác giữ nguyên. |
| `skills.json` | Skill riêng (hiện để trống), skill ngoài (Orca, knowledgelib) và công cụ CLI cần có. Skill công khai = mọi thư mục `skills/`. |
| `skill-hints.json` | Cụm từ → skill gợi ý cho hook `bin/skill-hint.py` (UserPromptSubmit). Hook chỉ in tối đa 2 gợi ý, không chạy skill, tắt bằng `SKILL_HINT_OFF=1`. Log tên skill ở `~/.claude/skill-hint.log`. |
| `Brewfile` | Công cụ cài qua Homebrew. |
| `bin/agy2` | Launcher cho tài khoản Antigravity CLI thứ hai (`~/.gemini-profiles/worker2`), được symlink vào `~/.local/bin/agy2`. Tự khởi tạo và mở khóa keychain riêng `agy2.keychain-db` trên macOS để tránh lỗi `Keychain Not Found (-25307)` mỗi 1 giờ khi refresh OAuth token. |

## Máy mới

1. Cài Homebrew, rồi `brew bundle --file profiles/personal/Brewfile`.
2. Cài tay:
   - Claude Code: `curl -fsSL https://claude.ai/install.sh | bash`.
   - Antigravity CLI (`agy`) nếu dùng.
   - Orca (ứng dụng). Orca tự cài `orca-cli`, `orca-computer-use` và hook của nó.
   - Codex (tuỳ chọn).
3. `bash install.sh --profile personal --with-moli` (thêm `--private <repo-riêng>/claude-profile` nếu có skill riêng)
   - Skill được symlink về checkout, nên về sau `git pull` là cập nhật xong.
   - Hook llmwiki cũ bị gỡ. Mọi thay đổi đều sao lưu vào `~/.claude/profile-backups/<giờ>/`.
   - `--with-moli` tải và chạy script cài chính thức của Moli (lexmount/moli). Bỏ cờ này thì `web-crawl` tự lùi về backend `builtin`.
4. Chạy thêm:
   - `bash install.sh --with-knowledgelib`
   - `rtk init -g`
   - `python3 bin/usage/install.py install` (statusline)
5. Khôi phục memory: `bash <repo-riêng>/claude-profile/restore-memory.sh`.
6. Đăng nhập bằng tay: `claude`, `gh auth login`, opencode, `agy login`, `agy2 login` (nếu dùng tài khoản Antigravity thứ hai; đăng nhập `agy2` xong có thể chạy lại `python3 bin/usage/install.py install` để gắn statusline cho `worker2`).
7. Kiểm: `python3 bin/harness-doctor.py --profile personal`.

## Lệnh

```bash
python3 bin/profile.py install [--private DIR] [--dry-run] [--force-docs] [--with-moli] [--keep-legacy-hooks]
python3 bin/profile.py check   [--private DIR] [--json]     # rc 1 khi có lỗi
python3 bin/profile.py context [--private DIR]              # ước lượng token profile nạp đầu phiên
```
