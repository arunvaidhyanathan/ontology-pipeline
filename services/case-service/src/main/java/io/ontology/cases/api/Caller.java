package io.ontology.cases.api;

import java.util.Set;
import java.util.stream.Collectors;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.GrantedAuthority;

/** Username and role codes of the signed-in caller. */
public record Caller(String username, Set<String> roles) {

    public static Caller of(Authentication auth) {
        Set<String> roles = auth.getAuthorities().stream().map(GrantedAuthority::getAuthority)
                .filter(a -> a.startsWith("ROLE_")).map(a -> a.substring(5)).collect(Collectors.toSet());
        return new Caller(auth.getName(), roles);
    }
}
