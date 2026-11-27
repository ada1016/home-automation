FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py gas_company.py addon_main.py ./
COPY static ./static
ENV PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python", "addon_main.py"]
