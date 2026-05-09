package co.ocr.lab.model;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.Map;

@JsonIgnoreProperties(ignoreUnknown = true)
public class ScanResult {
    @JsonProperty("document_type")
    private String documentType;
    private String status;
    @JsonProperty("overall_confidence")
    private Double overallConfidence;
    @JsonProperty("classification_confidence")
    private Double classificationConfidence;
    private java.util.List<String> errors;
    private String numero;
    private String nombres;
    private String apellidos;
    @JsonProperty("primer_nombre")
    private String primerNombre;
    @JsonProperty("segundo_nombre")
    private String segundoNombre;
    @JsonProperty("primer_apellido")
    private String primerApellido;
    @JsonProperty("segundo_apellido")
    private String segundoApellido;
    @JsonProperty("fecha_nacimiento")
    private String fechaNacimiento;
    @JsonProperty("fecha_expiracion")
    private String fechaExpiracion;
    private String sexo;
    @JsonProperty("lugar_nacimiento")
    private String lugarNacimiento;
    @JsonProperty("field_confidence")
    private Map<String, Double> fieldConfidence;

    public String getDocumentType() { return documentType; }
    public void setDocumentType(String documentType) { this.documentType = documentType; }

    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }

    public Double getOverallConfidence() { return overallConfidence; }
    public void setOverallConfidence(Double overallConfidence) { this.overallConfidence = overallConfidence; }

    public Double getClassificationConfidence() { return classificationConfidence; }
    public void setClassificationConfidence(Double classificationConfidence) { this.classificationConfidence = classificationConfidence; }

    public java.util.List<String> getErrors() { return errors; }
    public void setErrors(java.util.List<String> errors) { this.errors = errors; }

    public String getNumero() { return numero; }
    public void setNumero(String numero) { this.numero = numero; }

    public String getNombres() { return nombres; }
    public void setNombres(String nombres) { this.nombres = nombres; }

    public String getApellidos() { return apellidos; }
    public void setApellidos(String apellidos) { this.apellidos = apellidos; }

    public String getPrimerNombre() { return primerNombre; }
    public void setPrimerNombre(String primerNombre) { this.primerNombre = primerNombre; }

    public String getSegundoNombre() { return segundoNombre; }
    public void setSegundoNombre(String segundoNombre) { this.segundoNombre = segundoNombre; }

    public String getPrimerApellido() { return primerApellido; }
    public void setPrimerApellido(String primerApellido) { this.primerApellido = primerApellido; }

    public String getSegundoApellido() { return segundoApellido; }
    public void setSegundoApellido(String segundoApellido) { this.segundoApellido = segundoApellido; }

    public String getFechaNacimiento() { return fechaNacimiento; }
    public void setFechaNacimiento(String fechaNacimiento) { this.fechaNacimiento = fechaNacimiento; }

    public String getFechaExpiracion() { return fechaExpiracion; }
    public void setFechaExpiracion(String fechaExpiracion) { this.fechaExpiracion = fechaExpiracion; }

    public String getSexo() { return sexo; }
    public void setSexo(String sexo) { this.sexo = sexo; }

    public String getLugarNacimiento() { return lugarNacimiento; }
    public void setLugarNacimiento(String lugarNacimiento) { this.lugarNacimiento = lugarNacimiento; }

    public Map<String, Double> getFieldConfidence() { return fieldConfidence; }
    public void setFieldConfidence(Map<String, Double> fieldConfidence) { this.fieldConfidence = fieldConfidence; }
}