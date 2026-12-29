import socket

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# Connect to 127.0.0.1:8080.
client.connect(("127.0.0.1", 8080))
# Send the message "CPU: 35%".
client.sendall(b"CPU: 35%")

client.close()