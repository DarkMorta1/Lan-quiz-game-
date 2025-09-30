import socket
import json

SERVER_IP = input("Enter server IP (e.g. 127.0.0.1 or 192.168.1.3): ").strip()
PORT = 12345
NAME = input("Enter your name: ").strip()

def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((SERVER_IP, PORT))
        sock.sendall(NAME.encode())

        while True:
            data = sock.recv(4096).decode()
            if not data:
                break
            message = json.loads(data)

            if message["type"] == "question":
                print("\n\n🧠 Question:", message["question"])
                for opt in message["options"]:
                    print(opt)
                print(f"⏳ You have {message['timeout']} seconds to answer.")
                answer = input("Your answer (A/B/C/D): ").strip().upper()
                sock.sendall(answer.encode())

            elif message["type"] == "score":
                print("\n📊 Current Scores:")
                for name, score in message["scores"].items():
                    print(f"{name}: {score}")

            elif message["type"] == "end":
                print("\n🏁 Final Scores:")
                for name, score in message["scores"].items():
                    print(f"{name}: {score}")
                print("\n[✔] Quiz ended. Thanks for playing!")
                break
    except Exception as e:
        print(f"[!] Connection error: {e}")
    finally:
        sock.close()

if __name__ == "__main__":
    main()
