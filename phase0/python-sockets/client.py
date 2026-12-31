import socket

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# Connect to 127.0.0.1:8080.
client.connect(("127.0.0.1", 8080))
# Send the messages "CPU: 35%" and "MEMORY: 512 MB".
client.sendall(b"CPU: 35%\n")
client.sendall(b"MEMORY: 512 MB\n")

client.close()