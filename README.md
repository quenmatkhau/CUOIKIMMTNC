# Campus 3-Layer Network Infrastructure

> **Môn học:** Mạng Máy Tính Nâng Cao  
> **Đề tài:** Tái thiết kế Hạ tầng Mạng Doanh nghiệp theo mô hình Zero Trust  
> **Công nghệ:** Mininet · FRRouting (OSPF) · iptables (NAT/ACL) · Python · Matplotlib

---

## Yêu cầu hệ thống

```bash
# Cài đặt các phụ thuộc cần thiết
sudo apt-get install -y mininet frr iperf3

# Cài đặt thư viện Python
pip3 install matplotlib python-pptx --break-system-packages
```

---

## Cấu trúc thư mục

```
CUOIKIMMTNC/
├── src/
│   ├── topology(1).py        # Topology Mininet chính
│   ├── acl.sh                # Script áp dụng / gỡ Firewall ACL
│   ├── load_balancer.py      # Cân bằng tải động (chạy trong Mininet)
│   ├── benchmark.py          # Đo Performance Overhead NAT/ACL
│   ├── attack_sim.py         # Mô phỏng tấn công Port Scan + Ping Sweep
│   ├── generate_heatmap.py   # Tạo Threat Intelligence Heatmap từ dmesg
│   ├── plot_lb.py            # Vẽ biểu đồ Load Balancer từ CSV
│   ├── generate_dummy_csv.py # Tạo dữ liệu CSV mẫu để test biểu đồ
│   └── make_slides.py        # Tạo file PowerPoint trình bày
├── result/
│   ├── lb_traffic.csv            # Log lưu lượng Load Balancer
│   ├── load_balancer_chart.png   # Biểu đồ Load Balancing
│   ├── threat_heatmap.png        # Heatmap Threat Intelligence
│   ├── performance_overhead.txt  # Kết quả đo hiệu năng
│   └── presentation.pptx         # File PowerPoint trình bày
└── report/                    # Báo cáo LaTeX
```

---

## Quy trình chạy đầy đủ (Phase 1 → 4)

### Phase 1 — Khởi động Topology & OSPF

```bash
# Bước 1: Khởi động toàn bộ mạng Mininet
sudo python3 src/topology\(1\).py
```

Chờ thông báo **`--- OSPF Converged!`** xuất hiện (tối đa 45 giây).  
Bảng định tuyến OSPF đầy đủ sẽ tự động in ra terminal.

Sau đó Mininet CLI sẽ mở ra:
```
mininet>
```

---

### Phase 2 — Áp dụng Firewall ACL

**Từ trong Mininet CLI:**
```
mininet> core bash src/acl.sh apply
```

**Kiểm tra kết nối hợp lệ (IT → Server 1):**
```
mininet> it_pc ping -c 3 172.16.1.10
```

**Kiểm tra ACL chặn đúng (HR → Server 1 phải bị DROP):**
```
mininet> hr_pc ping -c 3 172.16.1.10
```

**Gỡ ACL khi cần test baseline:**
```
mininet> core bash src/acl.sh drop
```

---

### Phase 2 — Đo Performance Overhead

Chạy **riêng biệt** (không cần Mininet đang chạy):
```bash
sudo python3 src/benchmark.py
```

Kết quả lưu tại `result/performance_overhead.txt`.

---

### Phase 3 — Cân bằng tải động

**Bước 1:** Đảm bảo Mininet đang chạy (topology đã khởi động).

**Bước 2:** Từ Mininet CLI, khởi động Load Balancer trong tiến trình nền:
```
mininet> core python3 src/load_balancer.py &
```

**Bước 3:** Tạo tải cho Server 1 từ máy `outside`:
```
mininet> outside iperf3 -c 203.0.113.100 -p 80 -t 60 -b 30M &
```

**Bước 4:** Theo dõi quá trình chuyển hướng trong terminal Load Balancer.

**Bước 5:** Vẽ biểu đồ sau khi kết thúc (thoát Mininet trước):
```bash
python3 src/plot_lb.py
```

Biểu đồ lưu tại `result/load_balancer_chart.png`.

> **Demo nhanh (không cần chạy thật):** Tạo dữ liệu mẫu rồi vẽ luôn:
> ```bash
> python3 src/generate_dummy_csv.py
> python3 src/plot_lb.py
> ```

---

### Phase 4 — Mô phỏng Tấn công & Threat Intelligence

**Bước 1:** Đảm bảo Mininet đang chạy và ACL đã được áp dụng.

**Bước 2:** Chạy kịch bản tấn công từ máy `outside`:
```
mininet> outside python3 src/attack_sim.py
```

Chạy kịch bản Lateral Movement từ máy `hr_pc`:
```
mininet> hr_pc python3 src/attack_sim.py
```

**Bước 3:** Thoát Mininet (`exit`), sau đó tạo Heatmap từ kernel logs:
```bash
sudo python3 src/generate_heatmap.py
```

Heatmap lưu tại `result/threat_heatmap_<timestamp>.png`.

> **Yêu cầu:** Script đọc log từ `dmesg`, cần quyền `sudo`.

---

## Tạo tài liệu trình bày

### PowerPoint (8 slides)

```bash
python3 src/make_slides.py
```

File lưu tại `result/presentation.pptx`. Mở bằng:
```bash
xdg-open result/presentation.pptx
```

### Báo cáo PDF (LaTeX)

```bash
cd report
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex   # Chạy lần 3 để cập nhật ToC
```

> Cần cài: `sudo apt-get install -y texlive-full latexmk`

---

## Tóm tắt nhanh — Chạy Demo lần đầu

```bash
# 1. Khởi động mạng
sudo python3 src/topology\(1\).py

# --- Trong Mininet CLI ---
# 2. Bật Firewall
core bash src/acl.sh apply
# 3. Bật Load Balancer
core python3 src/load_balancer.py &
# 4. Tạo tải iperf3 (Web traffic port 80)
outside iperf3 -c 203.0.113.100 -p 80 -t 40 -b 30M &
# 5. Tấn công mô phỏng
outside python3 src/attack_sim.py
hr_pc python3 src/attack_sim.py
# 5. Thoát
exit

# --- Ngoài terminal ---
# 6. Vẽ biểu đồ Load Balancer
python3 src/plot_lb.py
# 7. Tạo Heatmap
sudo python3 src/generate_heatmap.py
# 8. Tạo PowerPoint
python3 src/make_slides.py
```

---

## Lưu ý khi chạy lại

- **Dọn dẹp Mininet** nếu bị lỗi "file exists":  
  ```bash
  sudo mn --clean
  ```
- **FRR daemon** được tự động khởi/tắt theo `topology.py`, không cần thao tác thủ công.
- **Kết quả Load Balancer** (`lb_traffic.csv`) bị ghi đè mỗi lần chạy. Backup trước nếu cần.
