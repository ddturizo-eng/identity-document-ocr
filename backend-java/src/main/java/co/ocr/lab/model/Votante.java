package co.ocr.lab.model;

import com.fasterxml.jackson.annotation.JsonProperty;

public class Votante {
    private String id;
    private String identificacion;
    
    @JsonProperty("primer_nombre")
    private String primerNombre;
    
    @JsonProperty("segundo_nombre")
    private String segundoNombre;
    
    @JsonProperty("primer_apellido")
    private String primerApellido;
    
    @JsonProperty("segundo_apellido")
    private String segundoApellido;
    
    private String sexo;
    
    @JsonProperty("fecha_nacimiento")
    private String fechaNacimiento;
    
    @JsonProperty("lugar_nacimiento")
    private String lugarNacimiento;
    
    @JsonProperty("document_type")
    private String documentType;
    
    private Double confidence;
    
    @JsonProperty("scanned_at")
    private String scannedAt;

    public Votante() {}

    public String getId() { return id; }
    public void setId(String id) { this.id = id; }

    public String getIdentificacion() { return identificacion; }
    public void setIdentificacion(String identificacion) { this.identificacion = identificacion; }

    public String getPrimerNombre() { return primerNombre; }
    public void setPrimerNombre(String primerNombre) { this.primerNombre = primerNombre; }

    public String getSegundoNombre() { return segundoNombre; }
    public void setSegundoNombre(String segundoNombre) { this.segundoNombre = segundoNombre; }

    public String getPrimerApellido() { return primerApellido; }
    public void setPrimerApellido(String primerApellido) { this.primerApellido = primerApellido; }

    public String getSegundoApellido() { return segundoApellido; }
    public void setSegundoApellido(String segundoApellido) { this.segundoApellido = segundoApellido; }

    public String getSexo() { return sexo; }
    public void setSexo(String sexo) { this.sexo = sexo; }

    public String getFechaNacimiento() { return fechaNacimiento; }
    public void setFechaNacimiento(String fechaNacimiento) { this.fechaNacimiento = fechaNacimiento; }

    public String getLugarNacimiento() { return lugarNacimiento; }
    public void setLugarNacimiento(String lugarNacimiento) { this.lugarNacimiento = lugarNacimiento; }

    public String getDocumentType() { return documentType; }
    public void setDocumentType(String documentType) { this.documentType = documentType; }

    public Double getConfidence() { return confidence; }
    public void setConfidence(Double confidence) { this.confidence = confidence; }

    public String getScannedAt() { return scannedAt; }
    public void setScannedAt(String scannedAt) { this.scannedAt = scannedAt; }
}