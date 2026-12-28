FROM python:3.14-slim
WORKDIR /app

# Installed before copying the code, so code changes don't reinstall packages.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY database.py seed.py server.py ./

# Tells server.py to listen on the network instead of standard input.
ENV LIBRARY_TRANSPORT=http
EXPOSE 8000

# Every start gets fresh fake data, then runs the server.
CMD ["sh", "-c", "python seed.py && exec python server.py"]
