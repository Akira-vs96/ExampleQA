FROM python:3.13-slim
WORKDIR /app
COPY sro_proxy/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY sro_proxy /app/sro_proxy
COPY sro11 /app/sro11
COPY sro12 /app/sro12
EXPOSE 8080 8091
