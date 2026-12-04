{{/*
Expand the name of the chart.
*/}}
{{- define "lomas.prometheus.name" -}}
prometheus
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "lomas.prometheus.fullname" -}}
{{- printf "%s-prometheus" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "lomas.prometheus.labels" -}}
helm.sh/chart: {{ include "lomas.chart" . }}
{{ include "lomas.prometheus.selectorLabels" . }}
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
{{- define "lomas.prometheus.selectorLabels" -}}
app.kubernetes.io/name: {{ include "lomas.prometheus.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
