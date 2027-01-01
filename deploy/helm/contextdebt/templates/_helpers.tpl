{{- define "contextdebt.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "contextdebt.fullname" -}}
{{- printf "%s-%s" .Release.Name (include "contextdebt.name" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}
