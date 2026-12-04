{{/*
Expand the name of the chart.
*/}}
{{- define "lomas.otel.name" -}}
otel
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "lomas.otel.fullname" -}}
{{- printf "%s-otel" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "lomas.otel.labels" -}}
helm.sh/chart: {{ include "lomas.chart" . }}
{{ include "lomas.otel.selectorLabels" . }}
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
{{- define "lomas.otel.selectorLabels" -}}
app.kubernetes.io/name: {{ include "lomas.otel.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
