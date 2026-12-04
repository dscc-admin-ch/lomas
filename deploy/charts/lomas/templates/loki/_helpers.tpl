{{/*
Expand the name of the chart.
*/}}
{{- define "lomas.loki.name" -}}
loki
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "lomas.loki.fullname" -}}
{{- printf "%s-loki" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "lomas.loki.labels" -}}
helm.sh/chart: {{ include "lomas.chart" . }}
{{ include "lomas.loki.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.commonLabels }}
{{ toYaml . }}
{{- end }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "lomas.loki.selectorLabels" -}}
app.kubernetes.io/name: {{ include "lomas.loki.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
