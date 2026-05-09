package co.ocr.lab.repository;

import co.ocr.lab.model.Votante;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

public class VotanteRepository {
    
    private final Map<String, Votante> storage = new ConcurrentHashMap<>();

    public Votante save(Votante votante) {
        storage.put(votante.getId(), votante);
        return votante;
    }

    public Votante findById(String id) {
        return storage.get(id);
    }

    public List<Votante> findAll() {
        return new ArrayList<>(storage.values());
    }

    public void deleteById(String id) {
        storage.remove(id);
    }

    public long count() {
        return storage.size();
    }
}