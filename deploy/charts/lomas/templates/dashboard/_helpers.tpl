{{- define "lomas.dashboard.name" -}}
dashboard
{{- end }}

{{- define "lomas.dashboard.fullname" -}}
{{- printf "%s-dashboard" (include "lomas.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "lomas.dashboard.labels" -}}
helm.sh/chart: {{ include "lomas.chart" . }}
{{ include "lomas.dashboard.selectorLabels" . }}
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
{{- define "lomas.dashboard.selectorLabels" -}}
app.kubernetes.io/name: {{ include "lomas.dashboard.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "lomas.dashboard.serviceAccountName" -}}
{{- if .Values.dashboard.serviceAccount.create }}
{{- default (include "lomas.dashboard.fullname" .) .Values.dashboard.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.dashboard.serviceAccount.name }}
{{- end }}
{{- end }}


{{/*
Secret
*/}}
{{- define "lomas.dashboard.secretName" -}}
    {{- if .Values.dashboard.streamlitServerSecrets.existingSecret -}}
        {{- printf "%s" (tpl .Values.dashboard.streamlitServerSecrets.existingSecret $) -}}
    {{- else -}}
        {{ include "lomas.dashboard.fullname" .}}
    {{- end -}}
{{- end -}}
{{- define "lomas.dashboard.secretKey" -}}
    {{- if and .Values.dashboard.streamlitServerSecrets.existingSecret .Values.dashboard.streamlitServerSecrets.existingSecretKey -}}
        {{- printf "%s" (tpl .Values.dashboard.streamlitServerSecrets.existingSecretKey $) -}}
    {{- else -}}
        {{- printf "secrets.toml" -}}
    {{- end -}}
{{- end -}}
