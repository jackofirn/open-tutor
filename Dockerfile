FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir . && useradd --create-home student && mkdir /data && chown student /data
USER student
ENV OPEN_TUTOR_DATA=/data
VOLUME /data
EXPOSE 8000
CMD ["open-tutor", "--host", "0.0.0.0"]
