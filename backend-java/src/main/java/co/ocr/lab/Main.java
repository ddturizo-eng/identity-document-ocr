package co.ocr.lab;

import io.javalin.Javalin;

import com.fasterxml.jackson.databind.ObjectMapper;

import co.ocr.lab.model.ScanResult;
import co.ocr.lab.model.Votante;
import co.ocr.lab.service.OcrPythonService;
import co.ocr.lab.repository.VotanteRepository;

import java.util.Map;
import java.util.UUID;

public class Main {
    
    private static final String PYTHON_API_URL = System.getenv().getOrDefault("OCR_PYTHON_API_URL", "http://localhost:8000");
    private static final int PORT = Integer.parseInt(System.getenv().getOrDefault("PORT", "8080"));

    public static void main(String[] args) {
        System.out.println("Starting OCR-Lab Backend with Javalin...");
        System.out.println("Python API URL: " + PYTHON_API_URL);
        System.out.println("Server port: " + PORT);

        OcrPythonService ocrService = new OcrPythonService(PYTHON_API_URL);
        VotanteRepository votanteRepo = new VotanteRepository();
        ObjectMapper objectMapper = new ObjectMapper();

        Javalin app = Javalin.create(config -> {
            config.bundledPlugins.enableCors(cors ->
                cors.addRule(it -> it.anyHost())
            );
        }).start(PORT);

        // ========== Endpoints ==========

        // Health check
        app.get("/health", ctx -> {
            ctx.json(Map.of(
                "status", "ok",
                "engine", "Javalin",
                "python_api", PYTHON_API_URL
            ));
        });

        // Tipos de documentos soportados
        app.get("/types", ctx -> {
            ctx.json(java.util.List.of(
                Map.of("value", "auto", "label", "Detección automática", "description", "El sistema clasifica el documento automáticamente"),
                Map.of("value", "cedula_digital", "label", "Cédula Digital", "description", "Cédula de Ciudadanía digital (policarbonato, 2018+)"),
                Map.of("value", "cedula_amarilla", "label", "Cédula Amarilla", "description", "Cédula de Ciudadanía clásica con fondo amarillo"),
                Map.of("value", "tarjeta_identidad", "label", "Tarjeta de Identidad", "description", "Tarjeta de Identidad para menores de edad")
            ));
        });

        // Scan endpoint
        app.post("/api/scan", ctx -> {
            try {
                // Obtener archivos multipart - Javalin 6.x API
                var frontFile = ctx.uploadedFile("front");
                byte[] frontBytes = null;
                if (frontFile != null) {
                    frontBytes = frontFile.content().readAllBytes();
                }

                if (frontBytes == null || frontBytes.length == 0) {
                    ctx.status(400).json(Map.of("error", "Archivo front requerido"));
                    return;
                }

                byte[] backBytes = null;
                var backFile = ctx.uploadedFile("back");
                if (backFile != null) {
                    backBytes = backFile.content().readAllBytes();
                }

                String docType = ctx.formParam("doc_type");
                if (docType == null) docType = "auto";

                // Llamar a la API Python
                ScanResult scanResult = ocrService.scan(frontBytes, backBytes, docType);

                if (scanResult == null || "failed".equals(scanResult.getStatus())) {
                    ctx.status(422).json(Map.of("error", "No se pudo procesar el documento"));
                    return;
                }

                // Guardar votante
                Votante votante = new Votante();
                votante.setId(UUID.randomUUID().toString());
                votante.setIdentificacion(scanResult.getNumero());
                votante.setPrimerNombre(scanResult.getPrimerNombre());
                votante.setSegundoNombre(scanResult.getSegundoNombre());
                votante.setPrimerApellido(scanResult.getPrimerApellido());
                votante.setSegundoApellido(scanResult.getSegundoApellido());
                votante.setSexo(scanResult.getSexo());
                votante.setFechaNacimiento(scanResult.getFechaNacimiento());
                votante.setLugarNacimiento(scanResult.getLugarNacimiento());
                votante.setDocumentType(scanResult.getDocumentType());
                votante.setConfidence(scanResult.getOverallConfidence());

                votanteRepo.save(votante);

                ctx.status(201).json(votante);

            } catch (Exception e) {
                e.printStackTrace();
                ctx.status(500).json(Map.of("error", "Error interno: " + e.getMessage()));
            }
        });

        // Get votante by ID
        app.get("/api/scan/{id}", ctx -> {
            String id = ctx.pathParam("id");
            Votante votante = votanteRepo.findById(id);
            if (votante != null) {
                ctx.json(votante);
            } else {
                ctx.status(404).json(Map.of("error", "Votante no encontrado"));
            }
        });

        // Get all voters
        app.get("/api/votantes", ctx -> {
            ctx.json(votanteRepo.findAll());
        });

        System.out.println("OCR-Lab Backend ready at http://localhost:" + PORT);
    }
}