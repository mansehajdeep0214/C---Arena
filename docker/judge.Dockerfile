FROM gcc:13-bookworm

# Create unprivileged user for isolated C compilation & execution
RUN groupadd -r judge && useradd -r -g judge -d /sandbox -s /sbin/nologin judge \
    && mkdir -p /sandbox && chown -R judge:judge /sandbox

WORKDIR /sandbox
USER judge

# Default command overridden at runtime per judge invocation
CMD ["sleep", "infinity"]
