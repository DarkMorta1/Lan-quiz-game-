import socket
import threading
import json
import time
import sys
import traceback

HOST = '0.0.0.0'  # Listen on all interfaces
PORT = 3000
clients = {}
scores = {}
lock = threading.Lock()

# Load questions safely with encoding and error handling
try:
    with open('questions.json', 'r', encoding='utf-8') as f:
        questions = json.load(f)
    print(f"[✔] Loaded {len(questions)} questions from questions.json")
except Exception as e:
    print(f"[✖] Failed to load questions.json: {e}")
    sys.exit(1)

def handle_client(conn, addr):
    try:
        name = conn.recv(1024).decode().strip()
        if not name:
            print(f"[!] Connection from {addr} closed before sending name.")
            conn.close()
            return

        with lock:
            clients[conn] = name
            scores.setdefault(name, 0)
        print(f"[+] {name} connected from {addr}")

        # Keep connection alive until disconnect or error
        while True:
            data = conn.recv(1024)
            if not data:
                break
        print(f"[-] {name} disconnected.")
    except Exception as e:
        print(f"[!] Error with client {addr}: {e}")
    finally:
        with lock:
            if conn in clients:
                left_name = clients.pop(conn)
                scores.pop(left_name, None)
        conn.close()

def broadcast_question(q_index):
    question = questions[q_index]
    data = {
        "type": "question",
        "question": question["question"],
        "options": question["options"],
        "timeout": 15
    }
    with lock:
        for conn in list(clients.keys()):
            try:
                conn.sendall(json.dumps(data).encode())
            except Exception:
                name = clients.get(conn, 'Unknown')
                print(f"[!] Failed to send question to {name}")
                clients.pop(conn, None)

def collect_answers(q_index):
    answers = {}
    timeout = 15

    def recv_answer(conn):
        try:
            conn.settimeout(timeout)
            ans = conn.recv(1024).decode().strip().upper()
            with lock:
                name = clients.get(conn)
                if name:
                    answers[name] = ans
        except Exception:
            # Timeout or disconnect is okay here
            pass

    with lock:
        connections = list(clients.keys())
    threads = [threading.Thread(target=recv_answer, args=(conn,)) for conn in connections]

    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout)

    correct = questions[q_index]['answer'].upper()
    with lock:
        for name, ans in answers.items():
            if ans == correct:
                scores[name] += 1

def send_scores():
    data = {
        "type": "score",
        "scores": scores
    }
    with lock:
        for conn in list(clients.keys()):
            try:
                conn.sendall(json.dumps(data).encode())
            except Exception:
                name = clients.get(conn, 'Unknown')
                print(f"[!] Failed to send scores to {name}")
                clients.pop(conn, None)

def quiz_loop():
    for i in range(len(questions)):
        print(f"\n[!] Sending question {i + 1} of {len(questions)}")
        broadcast_question(i)
        collect_answers(i)
        send_scores()
        time.sleep(2)

    print("\n[✔] Quiz ended. Final scores:")
    with lock:
        for name, score in scores.items():
            print(f"{name}: {score}")

    end_message = {
        "type": "end",
        "scores": scores
    }
    with lock:
        for conn in list(clients.keys()):
            try:
                conn.sendall(json.dumps(end_message).encode())
                conn.close()
            except Exception:
                pass
        clients.clear()
        scores.clear()

def start_server():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind((HOST, PORT))
        s.listen()
        print(f"[🔌] Server started at {HOST}:{PORT}. Waiting for players...")

        while True:
            try:
                conn, addr = s.accept()
                threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()

                with lock:
                    count = len(clients)
                print(f"[ℹ️] Connected players: {count}")

                if count >= 2:
                    print("\n[▶] Enough players joined. Press Enter to start the quiz...")
                    input()
                    break
            except KeyboardInterrupt:
                print("\n[!] Server shutting down (Keyboard Interrupt)")
                break

        quiz_loop()
    except Exception as e:
        print(f"[!] Server error: {e}")
        traceback.print_exc()
    finally:
        s.close()
        print("[🔌] Server socket closed.")

if __name__ == "__main__":
    start_server()
