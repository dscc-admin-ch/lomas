{{/*
Expand the name of the chart.
*/}}
{{- define "lomas.grafana.name" -}}
grafana
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "lomas.grafana.fullname" -}}
{{- printf "%s-grafana" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "lomas.grafana.labels" -}}
helm.sh/chart: {{ include "lomas.chart" . }}
{{ include "lomas.grafana.selectorLabels" . }}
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
{{- define "lomas.grafana.selectorLabels" -}}
app.kubernetes.io/name: {{ include "lomas.grafana.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
