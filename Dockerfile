# Sandbox for the experiment runs: the agent only sees /work (this repo).
FROM eclipse-temurin:21-jdk

RUN apt-get update \
 && apt-get install -y --no-install-recommends git curl lsof python3 python3-yaml ca-certificates \
 && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
 && apt-get install -y --no-install-recommends nodejs \
 && npm i -g @stoplight/spectral-cli@6 @anthropic-ai/claude-code@2.1.358 \
 && rm -rf /var/lib/apt/lists/*

# Claude Code refuses to bypass permissions as root, so run as a normal user.
RUN useradd -m -s /bin/bash runner
USER runner
WORKDIR /work
CMD ["bash"]
