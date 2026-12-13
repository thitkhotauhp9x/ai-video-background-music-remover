# AI Video Background Music Remover

CLI xử lý **một video mỗi lần**, dùng Demucs để giữ stem `vocals` và FFmpeg để ghép giọng nói trở lại video. Video đầu ra được lưu **ngay cạnh video gốc**.

> Chất lượng tách phụ thuộc bản phối, codec và mức độ chồng lấn giữa lời thoại với nhạc. Hãy nghe kiểm tra kết quả trước khi sử dụng chính thức.

## Yêu cầu

- macOS + Docker Desktop.
- Docker Compose v2.
- Kết nối Internet ở lần đầu để tải Docker image và model Demucs.

## Chạy bằng Docker Compose

Đặt `compose.yaml` trong thư mục làm việc. Compose mount thư mục hiện tại (`$PWD`) vào `/workspace` trong container. Mount có quyền đọc/ghi để lưu file kết quả cạnh video nguồn; chương trình không sửa video nguồn.

Tải image:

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

Kết quả: `./final.mp4`. Có thể truyền `--name final.mp4`; phần mở rộng luôn lấy từ video đầu vào.

Nếu file đầu ra đã tồn tại, chương trình từ chối ghi đè. Chỉ khi muốn thay thế file cũ mới dùng:

```bash
docker compose run --rm avbmr "input.mp4" --overwrite
```

Chọn model hoặc thiết bị:

```bash
docker compose run --rm avbmr "input.mp4" --model htdemucs --device cpu
```

## Build image từ mã nguồn

```bash
docker compose build
docker compose run --rm avbmr "input.mp4"
```

Image mặc định trong Compose: `manhdtk59/ai-video-background-music-remover:0.2.0`. Đổi tag trong `compose.yaml` khi phát hành phiên bản mới.

## Cách hoạt động

1. Kiểm tra một file video đầu vào và audio stream.
2. FFmpeg trích audio đầu tiên thành WAV 44.1 kHz stereo.
3. Demucs chạy `--two-stems=vocals` trên CPU trong Docker.
4. FFmpeg copy video stream, mã hóa vocals thành AAC 192 kb/s và giữ metadata.
5. Chỉ đưa file tạm thành file đầu ra sau khi xử lý thành công.

Model Demucs được cache trong Docker named volume `demucs-cache`, tránh tải lại model ở các lần chạy sau.

## Kiểm thử

```bash
python -m pip install '.[dev]'
PYTHONPATH=src pytest -q
```

Unit tests kiểm tra quy tắc tên file đầu ra, giữ phần mở rộng, từ chối tên đường dẫn và kiểu file không hỗ trợ. Kiểm thử end-to-end cần Docker, video mẫu và tải model Demucs.

## Giới hạn

- Chỉ giữ video stream đầu tiên và thay audio bằng stem vocals; subtitle, nhiều audio track, chapter và stream phụ không được bảo toàn đầy đủ.
- Video stream được copy nguyên trạng; audio đầu ra là AAC 192 kb/s.
- Docker trên macOS chạy Linux container; mặc định Demucs dùng CPU, không dùng trực tiếp Apple MPS.
