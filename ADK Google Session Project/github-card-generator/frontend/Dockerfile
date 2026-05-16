FROM nginx:alpine

# Copy the frontend file
COPY index.html /usr/share/nginx/html/index.template.html

# We'll use an entrypoint script to substitute the BACKEND_URL env var
# into the index.html file at runtime.
RUN echo '#!/bin/sh' > /docker-entrypoint.d/40-subst-env.sh && \
    echo 'envsubst "\$BACKEND_URL" < /usr/share/nginx/html/index.template.html > /usr/share/nginx/html/index.html' >> /docker-entrypoint.d/40-subst-env.sh && \
    chmod +x /docker-entrypoint.d/40-subst-env.sh

# Default environment variable (can be overridden in docker-compose)
ENV BACKEND_URL=http://localhost:8080

EXPOSE 80
