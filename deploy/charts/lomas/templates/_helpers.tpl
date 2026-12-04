{{/*
Expand the name of the chart.
*/}}
{{- define "lomas.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
Component names are derived from it: "<fullname>-<component>".
*/}}
{{- define "lomas.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*Create chart name and version as used by the chart label.*/}}
{{- define "lomas.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*Selector labels (without component)*/}}
{{- define "lomas.selectorLabels" -}}
app.kubernetes.io/name: {{ include "lomas.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*Common labels (without component): for resources shared by several components.*/}}
{{- define "lomas.labels" -}}
helm.sh/chart: {{ include "lomas.chart" . }}
{{ include "lomas.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.commonLabels }}
{{ toYaml . }}
{{- end }}
{{- end }}

{{/*
Name of the service account used by the server and the worker.
*/}}
{{- define "lomas.serviceAccountName" -}}
{{- if .Values.server.serviceAccount.create }}
{{- default (include "lomas.fullname" .) .Values.server.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.server.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Trusted CA bundle (global.configCABundle): volume, volumeMount and env entries.
*/}}
{{- define "lomas.caBundle.volume" -}}
{{- if .Values.global.configCABundle.enabled -}}
- name: trusted-cabundle
  configMap:
    name: {{ .Values.global.configCABundle.name }}
    items:
      - key: {{ .Values.global.configCABundle.key }}
        path: {{ .Values.global.configCABundle.filename }}
{{- end }}
{{- end }}

{{- define "lomas.caBundle.volumeMount" -}}
{{- if .Values.global.configCABundle.enabled -}}
- name: trusted-cabundle
  mountPath: /etc/ssl/certs/{{ .Values.global.configCABundle.filename }}
  subPath: {{ .Values.global.configCABundle.filename }}
{{- end }}
{{- end }}

{{- define "lomas.caBundle.env" -}}
{{- if .Values.global.configCABundle.enabled -}}
- name: REQUESTS_CA_BUNDLE
  value: {{ printf "/etc/ssl/certs/%s" .Values.global.configCABundle.filename | quote }}
- name: SSL_CERT_FILE
  value: {{ printf "/etc/ssl/certs/%s" .Values.global.configCABundle.filename | quote }}
{{- end }}
{{- end }}
