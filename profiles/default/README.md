# Profile `default`

Hồ sơ mẫu Claude Code toàn cục (`~/.claude`). Muốn khác thì đặt `profiles/<tên>/` ở repo riêng, chỉ gồm file cần đổi; file thiếu lấy từ đây. Nguồn cho skill, chế độ hiển thị skill,
tuỳ chọn settings và hướng dẫn toàn cục. Mọi skill nay nằm trong repo này (13 skill giao diện đã viết lại độc lập, 2026-11-28), nên máy mới không cần repo riêng để có đủ skill.
Chỉ memory dự án còn ở repo riêng; `--private DIR` hoặc `MAH_PRIVATE_DIR` là tuỳ chọn, dùng khi cần skill riêng chưa rõ giấy phép.

| File | Vai trò |
|---|---|
| `CLAUDE.md`, `RTK.md` | Hướng dẫn toàn cục. Đã có bản khác thì chỉ báo lệch; `--force-docs` để thay (có sao lưu). |
| `settings.json` | Các khoá profile quản trong `~/.claude/settings.json` (model, effort, theme, `skillOverrides`...). Khoá khác giữ nguyên. |
| `permissions.json` | Rule `permissions.deny` (force-push, `--no-verify`, `git reset --hard`, `git clean`, `gh pr merge`, đọc `.env`). Lúc cài chỉ thêm rule còn thiếu, không gỡ rule có sẵn; hồ sơ riêng có `settings.json` vẫn nhận. Muốn bỏ hoặc thay, đặt `permissions.json` ở hồ sơ riêng. Rule so theo chữ của lệnh nên không bắt được `git push origin +main`; không phải ranh giới an toàn. |
| `skills.json` | Skill riêng (hiện để trống), skill ngoài (Orca, knowledgelib) và công cụ CLI cần có. Skill công khai = mọi thư mục `skills/`. |
| `skill-hints.json` | Cụm từ → skill gợi ý cho hook `bin/skill-hint.py` (UserPromptSubmit). Hook chỉ in tối đa 2 gợi ý, không chạy skill, tắt bằng `SKILL_HINT_OFF=1`. Log tên skill ở `~/.claude/skill-hint.log`. |
| `Brewfile` | Công cụ cài qua Homebrew. |
| `bin/agy-profile` | Động cơ launcher chung cho nhiều tài khoản Antigravity CLI (`~/.gemini-profiles/<profile>`), symlink vào `~/.local/bin/agy-profile`. Đọc danh sách cục bộ tại `~/.config/agy-profiles.conf` (`agy-profile sync` sinh các symlink ngắn như `agy2`, `agy3`...; `agy-profile board-sync` thêm hồ sơ còn thiếu vào agent-board; hai lệnh không được trỏ cùng một profile). Tự tạo/mở khóa keychain theo profile (`<profile>.keychain-db`, ưu tiên dùng lại keychain mặc định sẵn trong profile), bridge `.agents`/`.config`/`GEMINI.md`/`hooks.json`/`mcp_config.json`, bọc `gh` + `GIT_CONFIG_*` cho HTTPS GitHub chạy với `HOME=$REAL_HOME`, và copy mẫu `settings.json` lần đầu cho từng profile. |

## Máy mới

1. Cài Homebrew, rồi `brew bundle --file profiles/default/Brewfile`.
2. Cài tay:
   - Claude Code: `curl -fsSL https://claude.ai/install.sh | bash`.
   - Antigravity CLI (`agy`) nếu dùng.
   - Orca (ứng dụng). Orca tự cài `orca-cli`, `orca-computer-use` và hook của nó.
   - Codex (tuỳ chọn).
3. `bash install.sh --profile default --with-moli` (có hồ sơ riêng: `--profile <tên> --private <private-repo>`)
   - Skill được symlink về checkout, nên về sau `git pull` là cập nhật xong.
   - Hook llmwiki cũ bị gỡ. Mọi thay đổi đều sao lưu vào `~/.claude/profile-backups/<giờ>/`.
   - `--with-moli` tải và chạy script cài chính thức của Moli (lexmount/moli). Bỏ cờ này thì `web-crawl` tự lùi về backend `builtin`.
4. Chạy thêm:
   - `bash install.sh --with-knowledgelib`
   - `rtk init -g`
   - `python3 bin/usage/install.py install` (statusline)
5. Khôi phục memory: `bash <private-repo>/restore-memory.sh`.
6. Đăng nhập bằng tay: `claude`, `gh auth login`, opencode, `agy login`.
7. Nếu dùng thêm tài khoản Antigravity (ví dụ `agy2`, `agy3`), làm đúng thứ tự:
   1. Chép tay `~/.config/agy-profiles.conf` từ máy cũ. File này không nằm trong repo và là danh sách tài khoản duy nhất. Mỗi dòng `<lệnh> [profile]`, vd. `agy2 worker2`; mỗi profile chỉ một lệnh.
   2. `agy-profile sync` để tạo symlink.
   3. Đăng nhập từng tài khoản: `agy2 login`, `agy3 login`... Rồi chạy lại `python3 bin/usage/install.py install` để gắn statusline cho mọi profile trong `~/.gemini-profiles/*`.
   4. `agy-profile board-sync` (xem trước bằng `--dry-run`) để thêm `agy` và mọi lệnh trong conf vào agent-board. Hồ sơ đã có thì giữ nguyên; hồ sơ thừa chỉ được gợi ý `agent disable`. Lệnh này không tự chạy trong `sync` hay `install.sh`. Nếu `agent-handoff` không có trên PATH: `AGENT_HANDOFF_CMD="python3 -m agent_handoff" agy-profile board-sync`.
8. LLM do công ty cấp KHÔNG vào `agy-profiles.conf`. Khai tay trên đúng máy đó, qua một wrapper trên PATH (ví dụ `work-claude`) để hồ sơ không chứa đường dẫn máy:
   ```bash
   agent-handoff agent add --name work-claude --agent-cli claude \
     --launch terminal --terminal-title work-claude --launch-command work-claude
   ```
9. Kiểm: `python3 bin/harness-doctor.py --profile default`.

## Lệnh

```bash
python3 bin/profile.py install [--private DIR] [--dry-run] [--force-docs] [--with-moli] [--keep-legacy-hooks]
python3 bin/profile.py check   [--private DIR] [--json]     # rc 1 khi có lỗi
python3 bin/profile.py context [--private DIR]              # ước lượng token profile nạp đầu phiên
```
