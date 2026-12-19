FROM nginx:1.30-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY placeholder/ /usr/share/nginx/html/

HEALTHCHECK --interval=10s --timeout=5s --retries=5 \
    CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1/"]
