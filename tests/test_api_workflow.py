def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    

def test_create_student_and_prevent_duplicates(client):
    payload = {
        "email": "luca.verdi@uni.it",
        "full_name": "Luca Verdi",
        "matricola": "MAT2026999",
        "enrollment_year": 2026,
    }
    
    # 1. Creazione valida -> 201 Created
    res1 = client.post("/api/v1/users/students", json=payload)
    assert res1.status_code == 201
    data = res1.json()
    assert data["email"] == payload["email"]
    assert data["role"] == "student"
    assert "id" in data

    # 2. Stessa email -> 409 Conflict
    res2 = client.post("/api/v1/users/students", json=payload)
    assert res2.status_code == 409

    # 3. Email diversa ma stessa matricola -> 409 Conflict
    payload_duplicate_matricola = {**payload, "email": "altro@uni.it"}
    res3 = client.post("/api/v1/users/students", json=payload_duplicate_matricola)
    assert res3.status_code == 409
    
    
def test_full_academic_flow_and_capacity_limit(client):
    # 1. Creazione di un docente
    professor_response = client.post(
        "/api/v1/users/professors",
        json={
            "email": "prof.neri@uni.it",
            "full_name": "Prof. Marco Neri",
            "department": "Informatica",
            "title": "Professore Ordinario",
        },
    )
    assert professor_response.status_code == 201
    professor_id = professor_response.json()["id"]
    
    # 2. Creazione di un corso con capacità massima = 1 studente
    course_response = client.post(
        "/api/v1/academic/courses",
        json={
            "code": "LAB-01",
            "title": "Laboratorio Avanzato",
            "cfu": 6,
            "max_students": 1,
            "professor_id": professor_id,
        },
    )
    assert course_response.status_code == 201
    course_id = course_response.json()["id"]
    
    # 3. Creazione di due studenti
    student1_id = client.post(
        "/api/v1/users/students",
        json={
            "email": "student1@uni.it",
            "full_name": "Studente Uno",
            "matricola": "MAT0001",
            "enrollment_year": 2026,
        },
    ).json()["id"]
    
    student2_id = client.post(
        "/api/v1/users/students",
        json={
            "email": "student2@uni.it",
            "full_name": "Studente Due",
            "matricola": "MAT0002",
            "enrollment_year": 2026,
        },
    ).json()["id"]
    
    # 4. Iscrizione del primo studente -> 201 Created
    enrollment1 = client.post(
        "/api/v1/academic/enrollments",
        json={
            "student_id": student1_id,
            "course_id": course_id,
        },
    )
    assert enrollment1.status_code == 201
    enrollment_id = enrollment1.json()["id"]
    
    # 5. Doppia iscrizione dello stesso studente -> 409 Conflict
    enrollment_duplicate = client.post(
        "/api/v1/academic/enrollments",
        json={
            "student_id": student1_id,
            "course_id": course_id,
        },
    )
    assert enrollment_duplicate.status_code == 409
    
    # 6. Secondo studente tenta di iscriversi a un corso pieno -> 422 BusinessRuleViolation
    enrollment2 = client.post(
        "/api/v1/academic/enrollments",
        json={
            "student_id": student2_id,
            "course_id": course_id,
        },
    )
    assert enrollment2.status_code == 422
    
    # 7. Verbalizzazione voto 30 e lode (31) e controlla carriera dello studente
    grade_response = client.patch(
        f"/api/v1/academic/enrollments/{enrollment_id}/grade",
        json={"grade": 31},
    )
    assert grade_response.status_code == 200
    assert grade_response.json()["grade"] == 31
    
    career_response = client.get(f"/api/v1/academic/students/{student1_id}/career")
    assert career_response.status_code == 200
    assert len(career_response.json()) == 1
    assert career_response.json()[0]["grade"] == 31