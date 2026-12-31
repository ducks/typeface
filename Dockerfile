FROM rust:1.100-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends python3-venv make nodejs gcc libc6-dev && python3 -m venv /opt/env
ENV PATH="/opt/env/bin:${PATH}"
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN make test examples validate conformance && cargo build --locked --release
ENV PATH="/app/target/release:${PATH}"
CMD ["typeface","--help"]
