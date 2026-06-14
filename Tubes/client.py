import socket
import threading
import time
import csv
import os

target_ip = "10.79.21.26"
tcp_port = 8080
udp_port = 9090
csv_file = "hasil_qos.csv"


def save_csv(nama_test, latency, jitter, loss, throughput):
    """simpan hasil ke csv"""
    file_exist = os.path.isfile(csv_file)
    
    with open(csv_file, 'a', newline='') as f:
        writer = csv.writer(f)
        
        if not file_exist:
            writer.writerow(["Test", "Latency (ms)", "Jitter (ms)", "Loss (%)", "Throughput (KB/s)"])
        
        writer.writerow([nama_test, f"{latency:.2f}", f"{jitter:.2f}", f"{loss:.2f}", f"{throughput:.2f}"])
    
    print(f"[SAVE] Hasil disimpan ke {csv_file}")


def test_http(nama="HTTP Single Request"):
    """test http request ke proxy"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        mulai = time.time()
        sock.connect((target_ip, tcp_port))
        
        request = b"GET / HTTP/1.1\r\nHost: test\r\n\r\n"
        sock.sendall(request)
        
        response = b""
        sock.settimeout(5)
        
        while True:
            data = sock.recv(4096)
            if not data:
                break
            response += data
        
        durasi = time.time() - mulai
        print(f"\n[{nama}] Ukuran: {len(response)} bytes | Time: {durasi:.4f}s")
        
    except Exception as e:
        print(f"[ERROR HTTP] {e}")
    finally:
        sock.close()


def test_udp(jumlah_paket=100, ukuran_paket=512, interval=0.05, nama="UDP QoS"):
    """test udp ping ke proxy"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    rtt_list = []
    hilang = 0
    payload = b"x" * ukuran_paket
    total_data = jumlah_paket * ukuran_paket
    
    mulai_total = time.time()
    
    for i in range(jumlah_paket):
        mulai = time.time()
        sock.sendto(payload, (target_ip, udp_port))
        sock.settimeout(1)
        
        try:
            sock.recvfrom(2048)
            rtt = time.time() - mulai
            rtt_list.append(rtt)
        except:
            hilang += 1
        
        time.sleep(interval)
    
    akhir_total = time.time()
    sock.close()
    

    if rtt_list:
        latency = (sum(rtt_list) / len(rtt_list)) * 1000
    else:
        latency = 0
    
    jitter = 0
    if len(rtt_list) > 1:
        diffs = []
        for j in range(1, len(rtt_list)):
            diffs.append(abs(rtt_list[j] - rtt_list[j-1]))
        if diffs:
            jitter = (sum(diffs) / len(diffs)) * 1000
    
    throughput = total_data / (akhir_total - mulai_total) / 1024
    packet_loss = (hilang / jumlah_paket) * 100
    
    print(f"\n=== {nama} ===")
    print(f"Latency   : {latency:.2f} ms")
    print(f"Jitter    : {jitter:.2f} ms")
    print(f"Loss      : {packet_loss:.2f}%")
    print(f"Throughput: {throughput:.2f} KB/s")
    
    save_csv(nama, latency, jitter, packet_loss, throughput)


def multi_http(jumlah=5):
    """test concurrent http requests"""
    threads = []
    
    def worker(id):
        test_http(f"Client-{id}")
    
    for i in range(jumlah):
        t = threading.Thread(target=worker, args=(i+1,))
        t.start()
        threads.append(t)
    
    for t in threads:
        t.join()


if __name__ == "__main__":

    if os.path.exists(csv_file):
        os.remove(csv_file)
    
    print("=== NETWORK QoS TESTING ===\n")
    

    print("[1] Testing single HTTP...")
    test_http("Single HTTP")
    

    print("\n[2] Testing UDP QoS...")
    test_udp(jumlah_paket=100, ukuran_paket=1024, interval=0.05, nama="UDP Single")
    

    print("\n[3] Testing concurrent HTTP...")
    multi_http(5)
    
    print("\n[4] Testing intensive UDP...")
    test_udp(jumlah_paket=100, ukuran_paket=1024, interval=0.05, nama="UDP Intensive")
    
    print("\n=== TESTING SELESAI ===")
    print(f"Hasil ada di: {csv_file}")