# The latest long-term-support Jenkins, plus the tools our pipeline needs.
FROM docker:cli AS dockercli

FROM jenkins/jenkins:lts-jdk21

# The docker command, so Jenkins can build and run containers.
COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=dockercli /usr/local/libexec/docker/cli-plugins/docker-buildx \
     /usr/local/libexec/docker/cli-plugins/docker-buildx

# Pipelines, Git support, a clear pipeline view and safe use of secrets.
RUN jenkins-plugin-cli --plugins \
    workflow-aggregator git pipeline-graph-view credentials-binding
