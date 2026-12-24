FROM python:3.13-slim
WORKDIR /service
RUN pip install --no-cache-dir fastapi uvicorn
COPY assistant assistant
COPY app app
COPY data data
USER nobody
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.server:app", "--host", "0.0.0.0"]
