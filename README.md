# AI Video Background Music Remover

CLI xử lý **một video mỗi lần**, dùng Demucs để tách stem `vocals` và FFmpeg để ghép giọng nói trở lại video. Video đầu ra được lưu **ngay cạnh video gốc**.

## Yêu cầu

- macOS + Docker Desktop.
- Docker Compose v2.
- Kết nối Internet ở lần đầu để tải Docker image và model Demucs.

## Chạy bằng Docker Compose

Đặt `compose.yaml` trong thư mục làm việc và đặt video trong cùng thư mục. Compose mount thư mục hiện tại (`$PWD`) vào `/workspace` trong container. Mount có quyền đọc/ghi để lưu file kết quả cạnh video nguồn; chương trình không sửa file nguồn.

Tải image mới nhất từ GitHub Container Registry:

```bash
docker compose pull
```

Xử lý một video (mặc định thêm `.speech` trước phần mở rộng):

```bash
docker compose run --rm avbmr "input.mp4"
```

Kết quả: `./input.speech.mp4`.

Đặt tên đầu ra tùy chỉnh:

```bash
docker compose run --rm avbmr "input.mp4" --name final
```

Kết quả: `./final.mp4`. Phần mở rộng luôn lấy từ video đầu vào.

Nếu file đầu ra đã tồn tại, chương trình từ chối ghi đè. Chỉ khi muốn thay thế file cũ mới dùng:

```bash
docker compose run --rm avbmr "input.mp4" --overwrite
```

### Chọn phiên bản image

Compose mặc định dùng tag `latest`. Để dùng một release cụ thể:

```bash
AVBMR_TAG=v0.2.0 docker compose pull
AVBMR_TAG=v0.2.0 docker compose run --rm avbmr "input.mp4"
```

## Build image cục bộ

Nếu muốn build từ source thay vì pull image đã phát hành:

```bash
docker compose build
docker compose run --rm avbmr "input.mp4"
```

## GitHub Actions và phát hành

Repository có hai workflow:

- **CI**: chạy unit tests, compile Python và kiểm tra cú pháp Bash khi push lên `main` hoặc mở pull request vào `main`.
- **Release**: khi push tag dạng `v*` (ví dụ `v0.2.0`), GitHub Actions chạy test, build Docker image đa nền tảng `linux/amd64` và `linux/arm64`, push lên GHCR, rồi tạo GitHub Release.

Tạo một release mới:

```bash
git tag v0.2.0
git push origin v0.2.0
```

Image sau khi phát hành:

```text
ghcr.io/thitkhotauhp9x/ai-video-background-music-remover:v0.2.0
ghcr.io/thitkhotauhp9x/ai-video-background-music-remover:latest
```

Lần đầu publish, kiểm tra package trong GitHub: **Profile → Packages → ai-video-background-music-remover → Package settings**. Nếu muốn mọi người pull mà không đăng nhập, đổi package visibility thành **Public**.

## Cách hoạt động

1. Kiểm tra một file video đầu vào và audio stream.
2. FFmpeg trích audio đầu tiên thành WAV 44.1 kHz stereo.
3. Demucs chạy `--two-stems=vocals` trên CPU trong Docker.
4. FFmpeg copy video stream, mã hóa vocals thành AAC 192 kb/s và giữ metadata cơ bản.
5. Chỉ chuyển file tạm thành file đầu ra sau khi xử lý thành công.

Model Demucs được cache trong Docker named volume `demucs-cache`, tránh tải lại model ở các lần chạy sau.

## Kiểm thử

```bash
python -m pip install "typer>=0.12,<1.0" "pytest>=8,<9"
PYTHONPATH=src pytest -q
```

Unit tests kiểm tra quy tắc tên file đầu ra, giữ phần mở rộng, từ chối tên đường dẫn và các định dạng không hỗ trợ. Kiểm thử end-to-end cần Docker, video mẫu và tải model Demucs.

## Giới hạn

- Chỉ giữ video stream đầu tiên và thay audio bằng stem vocals; subtitle, nhiều audio track, chapter và stream phụ không được bảo toàn đầy đủ.
- Video stream được copy nguyên trạng; audio đầu ra là AAC 192 kb/s.
- Docker trên macOS chạy Linux container; mặc định Demucs dùng CPU, không dùng trực tiếp Apple MPS.
