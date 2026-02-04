package com.djjko.dnc;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

import org.junit.jupiter.api.Test;
import org.springframework.core.io.ClassPathResource;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestTemplate;

class DncApplicationTests {

    @Test
    void fast_api_test_glucose() throws IOException {

        RestTemplate restTemplate = new RestTemplate();
        String url = "http://127.0.0.1:8000/api/v1/glucose/predict"; 

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        // Input Test Json File
        ClassPathResource resource = new ClassPathResource("TestPred.json", getClass());
        
        if (!resource.exists()) {
            throw new RuntimeException("File Not Found");
        }

        String requestJson = new String(resource.getInputStream().readAllBytes(), StandardCharsets.UTF_8);

        HttpEntity<String> entity = new HttpEntity<>(requestJson, headers);
        
        try {
            ResponseEntity<String> response = restTemplate.postForEntity(url, entity, String.class);
            
            System.out.println("Response: " + response.getStatusCode());
            System.out.println("Body: " + response.getBody().substring(0, Math.min(response.getBody().length(), 200)) + "...");
            
        } catch (Exception e) {
            System.out.println("Error!");
            e.printStackTrace();
        }
    }

    @Test
    void food_image_upload_test() {

        RestTemplate restTemplate = new RestTemplate();
        String url = "http://127.0.0.1:8000/api/v1/food/predict"; 
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.MULTIPART_FORM_DATA);
        ClassPathResource resource = new ClassPathResource("01014001.jpg", getClass());
        
        if (!resource.exists()) {
            throw new RuntimeException("이미지 파일을 찾을 수 없습니다! src/test/resources 폴더를 확인하세요.");
        }

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        body.add("file", resource); 
        HttpEntity<MultiValueMap<String, Object>> requestEntity = new HttpEntity<>(body, headers);

        try {
            ResponseEntity<String> response = restTemplate.postForEntity(url, requestEntity, String.class);

            System.out.println("Response: " + response.getStatusCode());
            System.out.println("Body: " + response.getBody());

        } catch (Exception e) {
            System.out.println("❌ 요청 실패!");
            e.printStackTrace();
        }}
}