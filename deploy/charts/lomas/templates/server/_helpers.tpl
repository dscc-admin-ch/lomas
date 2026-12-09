{{/*Name of the components*/}}
{{- define "lomas.server.name" -}}server{{- end }}
{{- define "lomas.worker.name" -}}worker{{- end }}

{{/*Fullnames*/}}
{{- define "lomas.server.fullname" -}}
{{- printf "%s-server" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "lomas.worker.fullname" -}}
{{- printf "%s-worker" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*Selector labels*/}}
{{- define "lomas.server.selectorLabels" -}}
{{ include "lomas.selectorLabels" . }}
app.kubernetes.io/component: {{ include "lomas.server.name" . }}
{{- end }}
{{- define "lomas.worker.selectorLabels" -}}
{{ include "lomas.selectorLabels" . }}
app.kubernetes.io/component: {{ include "lomas.worker.name" . }}
{{- end }}

{{/*Labels*/}}
{{- define "lomas.server.labels" -}}
{{ include "lomas.labels" . }}
app.kubernetes.io/component: {{ include "lomas.server.name" . }}
{{- end }}
{{- define "lomas.worker.labels" -}}
{{ include "lomas.labels" . }}
app.kubernetes.io/component: {{ include "lomas.worker.name" . }}
{{- end }}

{{/*
Images: "repository@digest" if a digest is set, else "repository:tag".
The worker and the dashboard fall back to the server image for each unset field; they
only inherit the server digest if they override neither repository nor tag (otherwise
the digest would pin another image).
The demo setup job keeps its own image: a Job's pod template cannot be changed, so
following the server image would make helm upgrade fail whenever the server image changes.
*/}}
{{- define "lomas.image" -}}
{{- if .digest }}
{{- printf "%s@%s" .repository .digest }}
{{- else }}
{{- printf "%s:%s" .repository (toString .tag) }}
{{- end }}
{{- end }}
{{- define "lomas.server.image" -}}
{{- include "lomas.image" .Values.server.image }}
{{- end }}
{{- /* Image of a component that falls back to the server image: called with (dict "root" $ "image" <component image values>). */}}
{{- define "lomas.serverBasedImage" -}}
{{- $server := .root.Values.server.image }}
{{- $image := .image }}
{{- $digest := $image.digest }}
{{- if not (or $digest $image.repository $image.tag) }}
{{- $digest = $server.digest }}
{{- end }}
{{- include "lomas.image" (dict "repository" (default $server.repository $image.repository) "tag" (default $server.tag $image.tag) "digest" $digest) }}
{{- end }}
{{- define "lomas.serverBasedImagePullPolicy" -}}
{{- default .root.Values.server.image.pullPolicy .image.pullPolicy }}
{{- end }}
{{- define "lomas.worker.image" -}}
{{- include "lomas.serverBasedImage" (dict "root" . "image" .Values.worker.image) }}
{{- end }}
{{- define "lomas.worker.imagePullPolicy" -}}
{{- include "lomas.serverBasedImagePullPolicy" (dict "root" . "image" .Values.worker.image) }}
{{- end }}
{{- define "lomas.dashboard.image" -}}
{{- include "lomas.serverBasedImage" (dict "root" . "image" .Values.dashboard.image) }}
{{- end }}
{{- define "lomas.dashboard.imagePullPolicy" -}}
{{- include "lomas.serverBasedImagePullPolicy" (dict "root" . "image" .Values.dashboard.image) }}
{{- end }}

{{/* PVC names */}}
{{- define "lomas.server.dataPVCName" -}}
{{- printf "%s-%s" (include "lomas.server.fullname" .) "data" }}
{{- end}}
{{- define "lomas.server.backupPVCName" -}}
{{- printf "%s-%s" (include "lomas.server.fullname" .) "backup" }}
{{- end}}
{{- define "lomas.server.dbPVCName" -}}
{{- printf "%s-%s" (include "lomas.server.fullname" .) "db" }}
{{- end}}

{{/* Secrets names and keys  ------------------------------------------------------------*/}}

{{/* bootstrap secret */}}
{{- define "lomas.server.bootstrapSecretName" -}}
{{- $secretName := .Values.server.config.bootstrap.existingSecret -}}
{{- if $secretName -}}
    {{- printf "%s" (tpl $secretName $) -}}
{{- else -}}
    {{- printf "%s-server-bootstrap-secret" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{- define "lomas.server.bootstrapSecretKey" -}}
    {{- if and .Values.server.config.bootstrap.existingSecret .Values.server.config.bootstrap.existingSecretKey -}}
        {{- printf "%s" (tpl .Values.server.config.bootstrap.existingSecretKey $) -}}
    {{- else -}}
        {{- printf "bootstrap" -}}
    {{- end -}}
{{- end -}}

{{/* worker api key secret */}}
{{- define "lomas.server.workerApiKeySecretName" -}}
{{- $secretName := .Values.config.workerApiKey.existingSecret -}}
{{- if $secretName -}}
    {{- printf "%s" (tpl $secretName $) -}}
{{- else -}}
    {{- printf "%s-server-worker-api-key-secret" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{- define "lomas.server.workerApiKeySecretKey" -}}
    {{- if and .Values.config.workerApiKey.existingSecret .Values.config.workerApiKey.existingSecretKey -}}
        {{- printf "%s" (tpl .Values.config.workerApiKey.existingSecretKey $) -}}
    {{- else -}}
        {{- printf "worker_api_key" -}}
    {{- end -}}
{{- end -}}

{{/* s3 backup uri secret */}}
{{- define "lomas.server.s3BackupUriSecretName" -}}
{{- $secretName := .Values.server.config.s3Backup.uri.existingSecret -}}
{{- if $secretName -}}
    {{- printf "%s" (tpl $secretName $) -}}
{{- else -}}
    {{- printf "%s-server-s3-backup-uri-secret" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{- define "lomas.server.s3BackupUriSecretKey" -}}
    {{- if and .Values.server.config.s3Backup.uri.existingSecret .Values.server.config.s3Backup.uri.existingSecretKey -}}
        {{- printf "%s" (tpl .Values.server.config.s3Backup.uri.existingSecretKey $) -}}
    {{- else -}}
        {{- printf "s3-backup-uri" -}}
    {{- end -}}
{{- end -}}

{{/* Private DB credentials */}}
{{- define "lomas.server.private-db-credentials-secrets" -}}
{{- $result := list }}
{{- range $i, $cred := .Values.config.privateDbCredentials }}
  {{- $name := "" }}
  {{- if $cred.existingSecret }}
    {{- $name = $cred.existingSecret }}
  {{- else }}
    {{- $name = printf "%s-private-db-credentials-%d" (include "lomas.fullname" $) $i }}
  {{- end }}
  {{- $result = append $result (tpl $name $) }}
{{- end }}
{{- toYaml $result }}
{{- end }}

{{/*
Checksum of the secrets created by this chart, used as a pod annotation so that
pods restart when a secret changes. Secrets referenced with existingSecret are
not covered: restart the pods yourself when you rotate them.
Only the secrets' data is hashed, so that changing labels (e.g. the chart version)
does not restart the pods.
The server and the worker share this checksum, so the worker also restarts when a
secret it does not use changes (bootstrap credential, S3 backup URI). Accepted:
restarting the worker is cheap, and rotations are rare.
*/}}
{{- define "lomas.server.secretsChecksum" -}}
{{- $secrets := include (print $.Template.BasePath "/server/secrets.yaml") . }}
{{- $dbSecrets := include (print $.Template.BasePath "/server/private_db_credentials_secrets.yaml") . }}
{{- $data := list }}
{{- range regexSplit "(?m)^---\\s*$" (print $secrets "\n---\n" $dbSecrets) -1 }}
{{- with (fromYaml .).data }}
{{- $data = append $data . }}
{{- end }}
{{- end }}
{{- toJson $data | sha256sum }}
{{- end }}

{{/* Telemetry ----------------------------------------------------------------------------*/}}

{{/*
Collector endpoint: config.telemetry.collectorEndpoint if set,
otherwise the collector deployed by this chart (otel.create).
*/}}
{{- define "lomas.telemetry.collectorEndpoint" -}}
{{- if .Values.config.telemetry.collectorEndpoint }}
{{- .Values.config.telemetry.collectorEndpoint }}
{{- else if .Values.otel.create }}
{{- printf "http://%s:%v" (include "lomas.otel.fullname" .) .Values.otel.service.port }}
{{- end }}
{{- end }}

{{/* The bundled collector has no TLS, so insecure is forced when it is used. */}}
{{- define "lomas.telemetry.collectorInsecure" -}}
{{- if .Values.config.telemetry.collectorEndpoint }}
{{- .Values.config.telemetry.collectorInsecure }}
{{- else }}
{{- true }}
{{- end }}
{{- end }}

{{/* Environment shared by the server and the worker ----------------------------------------*/}}
{{- define "lomas.commonEnv" -}}
# The root filesystem is read-only: only /tmp (emptyDir) and the volumes are writable.
- name: HOME
  value: "/tmp"
- name: LOMAS_SERVER_LOG_LEVEL
  value: {{ .Values.config.logLevel | quote }}
- name: LOMAS_SERVER_LOMAS_LOG_LEVEL
  value: {{ .Values.config.lomasLogLevel | quote }}
- name: LOMAS_SERVER_WORKER_API_KEY
  valueFrom:
    secretKeyRef:
      name: {{ include "lomas.server.workerApiKeySecretName" . }}
      key: {{ include "lomas.server.workerApiKeySecretKey" . }}
- name: LOMAS_SERVER_OPENDP_FEATURES
  value: {{ toJson .Values.config.opendpFeatures | quote }}
{{- range $i, $credSecretName := (include "lomas.server.private-db-credentials-secrets" .) | fromYamlArray }}
- name: LOMAS_SERVER_PRIVATE_DB_CREDENTIALS__{{ $i }}
  valueFrom:
    secretKeyRef:
      name: {{ $credSecretName }}
      key: private-db-credentials
{{- end }}
{{- with .Values.config.telemetry }}
- name: LOMAS_SERVER_TELEMETRY__ENABLED
  value: {{ .enabled | quote }}
{{- if .enabled }}
- name: LOMAS_SERVER_TELEMETRY__SERVICE_NAME
  value: {{ .serviceName | quote }}
- name: LOMAS_SERVER_TELEMETRY__SERVICE_ID
  value: {{ .serviceId | quote }}
- name: LOMAS_SERVER_TELEMETRY__COLLECTOR_ENDPOINT
  value: {{ required "config.telemetry.enabled requires config.telemetry.collectorEndpoint or otel.create." (include "lomas.telemetry.collectorEndpoint" $) | quote }}
- name: LOMAS_SERVER_TELEMETRY__COLLECTOR_INSECURE
  value: {{ include "lomas.telemetry.collectorInsecure" $ | quote }}
- name: LOMAS_SERVER_TELEMETRY__COLLECTOR_LOG_CORRELATION
  value: {{ .collectorLogCorrelation | quote }}
{{- end }}
{{- end }}
{{- with include "lomas.caBundle.env" . }}
{{ . }}
{{- end }}
{{- end }}

{{/* Network policies -------------------------------------------------------------------*/}}

{{/*
Egress rules of the server or worker NetworkPolicy.
Arguments: (dict "root" $ "egress" <networkPolicy.egress values> "toServerAdmin" <bool>).
Allows DNS, the server admin port (worker), the bundled collector when telemetry uses it,
then the user's destinations (to) and raw rules (extraRules).
*/}}
{{- define "lomas.networkPolicy.egressRules" -}}
{{- $root := .root }}
{{- with .egress.dnsPorts }}
- to:
    - namespaceSelector: {}
  ports:
    {{- range . }}
    - port: {{ . }}
      protocol: UDP
    - port: {{ . }}
      protocol: TCP
    {{- end }}
{{- end }}
{{- if .toServerAdmin }}
- to:
    - podSelector:
        matchLabels:
          {{- include "lomas.server.selectorLabels" $root | nindent 10 }}
  ports:
    - port: admin-http
      protocol: TCP
{{- end }}
{{- with $root.Values.config.telemetry }}
{{- if and .enabled (not .collectorEndpoint) $root.Values.otel.create }}
- to:
    - podSelector:
        matchLabels:
          {{- include "lomas.otel.selectorLabels" $root | nindent 10 }}
  ports:
    - port: otlp-grpc
      protocol: TCP
{{- end }}
{{- end }}
{{- range .egress.to }}
{{- $protocol := default "TCP" .protocol }}
- to:
    - ipBlock:
        cidr: {{ required "networkPolicy.egress.to entries need a cidr." .cidr }}
        {{- with .except }}
        except:
          {{- toYaml . | nindent 10 }}
        {{- end }}
  {{- with .ports }}
  ports:
    {{- range . }}
    - port: {{ . }}
      protocol: {{ $protocol }}
    {{- end }}
  {{- end }}
{{- end }}
{{- with .egress.extraRules }}
{{ toYaml . }}
{{- end }}
{{- end }}
