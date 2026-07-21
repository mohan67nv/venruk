{{- define "venruk.configEnv" -}}
{{- range $key, $value := .Values.config }}
- name: {{ $key }}
  value: {{ $value | quote }}
{{- end }}
{{- end }}

{{- define "venruk.prometheusAnnotations" -}}
{{- if .Values.observability.prometheus.scrape }}
prometheus.io/scrape: "true"
prometheus.io/path: {{ .Values.observability.prometheus.path | quote }}
{{- end }}
{{- end }}
