# Kubernetes Deployment via Helm

We provide a Helm chart for deploying Lomas on a Kubernetes cluster. The chart is mainly developped for vanilla Kubernetes clusters but we also include some adaptations for RedHat Openshift clusters.

## Prerequisites

Before you begin, make sure you have the following:

1. **Kubernetes Cluster**: A running Kubernetes cluster.
   If you don't have one, you can set up a local cluster using Minikube
   or Kind, or use a cloud provider like GKE, EKS, or AKS.
2. **Helm**: Helm installed on your local machine.
   Follow the [official Helm installation guide](https://helm.sh/docs/intro/install/)
   if you haven't installed Helm yet.
3. **kubectl**: Kubernetes command-line tool `kubectl`
   installed and configured to communicate with your cluster.
   You can install `kubectl` by following the
   [official Kubernetes installation guide](https://kubernetes.io/docs/tasks/tools/install-kubectl/).

## Minimal deployment

The following outlines the steps required for a basic deployment:

1. **Download the Helm chart:** If deploying a released version of Lomas use

```sh
helm repo add lomas https://dscc-admin-ch.github.io/helm-charts
```

The source code for the chart can be found in the project repository under `deploy/charts/lomas/`.

2. **Download the values file:** Download the values file using

```sh
helm show values lomas/lomas-server > values.yaml
```

Alternatively, copy the file from `deploy/charts/lomas/values.yaml` in the project repository. The default values deploy the server and the worker only, for a production deployment on a standard Kubernetes cluster.

3. **Update the values file:** You need to update at least the following for the chart to work:
   - `server.config.authenticator.oidcDiscoveryUrl`: your IdP's discovery url.
   - `server.ingress.hostname`: a hostname supported by your cluster (on OpenShift, use `server.route` instead of `server.ingress`).
   - `server.config.bootstrap` and `config.workerApiKey`: they have no default and the installation fails until they are set, see [secret management](#kubernetes-secret-management). Use long random values, e.g. `openssl rand -hex 32`.

4. **Install the chart:** Run

```sh
helm install lomas lomas/lomas-server -f values.yaml
```

5. The chart's post-installation notes will show the server url. You can continue to the [administration section](../administration/index.md) for how to administer your Lomas instance.

The chart ships a `values.schema.json`: unknown or misspelled keys in your values file are rejected at install time.

## Demo deployment

`deploy/charts/lomas/values-demo.yaml` enables all components on top of the defaults: Dex as identity provider, the administration dashboard, the demo setup job and the observability stack (OpenTelemetry collector, Prometheus, Loki, Tempo, Grafana). Replace the `example.com` hostnames, then:

```sh
helm install lomas lomas/lomas-server -f values-demo.yaml
```

Dex is only included for testing purposes, do not use it in production!

## Production notes

- **Single server replica:** the admin database is a SQLite file on a `ReadWriteOnce` volume, so the server runs one pod and is updated with the `Recreate` strategy (short downtime on upgrades). Scale the worker with `worker.replicaCount`.
- **Storage:** the data volume (`server.pvc.data`, mounted at `/data`, e.g. for CSV datasets) is shared by the server and the worker, so it is `ReadWriteMany` by default. Not needed if your datasets are elsewhere (e.g. S3): set `server.pvc.data.enabled: false`. On clusters without `ReadWriteMany` storage, use `ReadWriteOnce` and schedule the worker on the server node, where both pods can mount the volume. `values-demo.yaml` does this: it labels the server pod (`server.podLabels`) and gives the worker a `podAffinity` on that label (`worker.affinity`, `topologyKey: kubernetes.io/hostname`). All workers then run on the server node. The affinity is only applied at scheduling: if the server moves to another node, its volume stays attached to the old node until the workers are gone, so restart them (`kubectl rollout restart deployment/<worker>`). The access mode of an existing PVC cannot be changed.
- **Long jobs:** `config.jobExpirySeconds` (default: 1 hour) must be longer than your longest job: a job still in progress after this delay is considered lost and queued again, so a longer job would run twice. It is also the worker's termination grace period, so that a stopping worker finishes its current job. Node drains, cluster upgrades or spot instances may enforce a shorter limit; jobs interrupted that way are queued again after `config.jobExpirySeconds`.
- **Worker disruptions:** with several workers, `worker.podDisruptionBudget.enabled` limits how many of them node drains and cluster upgrades evict at once (`maxUnavailable: 1` by default).
- **Health probes:** the server has startup, liveness and readiness probes on `/live` of the admin port (which also checks the user API), configurable in `server.startupProbe`, `server.livenessProbe` and `server.readinessProbe`. The worker has no probe: it is busy for the whole duration of a job, so it cannot answer one, and it exits (and is restarted) on failure.
- **Network policy:** `server.networkPolicy` (enabled by default) leaves the user port open and restricts the admin port (admin API and worker API) to the worker, and to the dashboard and demo setup job when deployed by the chart. Allow additional sources, e.g. a dashboard in another namespace, with `server.networkPolicy.adminExtraFrom`. `worker.networkPolicy` (enabled by default) denies all ingress to the worker, which only makes outgoing connections.
- **Egress restrictions** (disabled by default): `server.networkPolicy.egress` and `worker.networkPolicy.egress` restrict outgoing connections to DNS (`dnsPorts`), the server admin port (worker), the bundled collector when telemetry uses it, and your destinations: IP ranges and ports in `to`, or Kubernetes egress rules in `extraRules`. The server needs e.g. the OIDC provider and the S3 backup bucket, the worker the private databases. Standard network policies cannot match host names: allow external services by IP range.
- **Exposing the admin port** (disabled by default): `server.ingress.admin` or `server.route.admin` creates an ingress or OpenShift route to the admin port, on its own hostname. It exposes the worker API too (under `/w`, protected by the worker API key): restrict access, e.g. by source IP with an annotation. With the network policy, the admin route lets the OpenShift router in; the admin ingress needs the ingress controller pods in `server.networkPolicy.adminExtraFrom` (see the example in `values.yaml`).
- **Images:** `server.image.digest` (e.g. `sha256:...`) pins the image instead of the tag. `worker.image` and `dashboard.image` default to `server.image`; set any of their fields to use a different image (the server digest is then not inherited). `demoSetupJob.image` does not follow the server image: a Job cannot be updated, so `helm upgrade` would fail when the server image changes.
- **Security:** the server and the worker run as a non-root user (65532) with a read-only root filesystem, no capabilities and the `RuntimeDefault` seccomp profile; `/tmp` is an `emptyDir` limited to 1Gi (`server.tmpSizeLimit`, `worker.tmpSizeLimit`; the pod is evicted beyond it, and the server limit must exceed the admin database size since backups snapshot it in `/tmp`). On OpenShift, set `runAsUser`, `runAsGroup` and `fsGroup` to `null` in `server.podSecurityContext` and `worker.podSecurityContext`: the image runs under the uid assigned by OpenShift.
- **Service account token:** not mounted by default (`server.serviceAccount.automountServiceAccountToken: false`), as neither the server nor the worker uses the Kubernetes API. Enable it if your cloud identity setup (e.g. for S3 access) relies on it.
- **Telemetry:** set `config.telemetry.enabled` and `config.telemetry.collectorEndpoint` to send traces, metrics and logs to your OpenTelemetry collector.
- **Customization:** `commonLabels` adds labels to every resource; `server.podLabels`, `worker.podLabels` and `server.service.annotations` add pod labels and service annotations. `extraEnv`, `extraEnvFrom`, `extraVolumes` and `extraVolumeMounts` (under `server` and `worker`) take Kubernetes syntax, e.g. to set a lomas setting the chart does not expose (`LOMAS_SERVER_<SETTING>`).
- **Trusted CA bundle:** `global.configCABundle` mounts a CA bundle from a ConfigMap in the server, the worker and the dashboard.

## Kubernetes Secret Management

When deploying through the Helm chart, various secret values (e.g. credentials) are injected into Lomas containers at runtime.
In Kubernetes, secret values are stored separately and managed through a dedicated resource: Secrets.
Secret values are either provided to the Lomas chart directly via the values.yaml file (for testing purposes) or preferably via existing Kubernetes secrets.
Pods are restarted automatically when a secret created by the chart changes; when you rotate an existing secret, restart the pods yourself.
Here is a list of all secret resources used/created by the Lomas chart.

- **Server bootstrap credential**
  - Existing secret: `server.config.bootstrap.existingSecret` and `server.config.bootstrap.existingSecretKey`.
  - Setting the value: `server.config.bootstrap.value`.
- **Worker API key** (shared by the server and the worker)
  - Existing secret: `config.workerApiKey.existingSecret` and `config.workerApiKey.existingSecretKey`.
  - Setting the value: `config.workerApiKey.value`.
- **S3 backup uri** (if `server.config.s3Backup.enabled`)
  - Existing secret: `server.config.s3Backup.uri.existingSecret` and `server.config.s3Backup.uri.existingSecretKey`.
  - Setting the value: `server.config.s3Backup.uri.value`.
- **Admin dashboard**
  - Streamlit requires a secret file in TOML format for getting information related to authentication.
  - Existing secret: `dashboard.streamlitServerSecrets.existingSecret` and `dashboard.streamlitServerSecrets.existingSecretKey`.
  - `dashboard.streamlitServerSecrets.value` is used to set the value directly. Its `auth` fields have no default: set them (the client must match the OIDC provider, e.g. Dex), or the installation fails when the dashboard is enabled.
- **Private DB Credentials**
  - Credentials for external private databases are read by the Lomas server and worker through their configs and thus also injected as environment variables via Kubernetes secrets.
  - For each set of credentials to a private database, add an element to the list `config.privateDbCredentials`, either:
    - an existing secret: `existingSecret: <name of your secret>`. The secret key should be `private-db-credentials` and contain a valid json representation of the private database credentials.
    - the credentials themselves, in camelCase (e.g. `credentialsName`, `dbType`, `accessKeyId`, `secretAccessKey`).
