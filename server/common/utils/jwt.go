package utils

import (
	"time"

	"github.com/golang-jwt/jwt/v4"
)

// Claims represents the JWT claims for go-zero compatibility
type Claims struct {
	UserID   int64  `json:"userId"`
	Username string `json:"username"`
	jwt.RegisteredClaims
}

// GenerateToken generates a JWT token compatible with go-zero's JWT middleware
// Returns: token string, expireAt timestamp, error
func GenerateToken(userID int64, username, secret string, expireSeconds int64) (string, int64, error) {
	now := time.Now()
	expireAt := now.Add(time.Duration(expireSeconds) * time.Second).Unix()

	claims := Claims{
		UserID:   userID,
		Username: username,
		RegisteredClaims: jwt.RegisteredClaims{
			ExpiresAt: jwt.NewNumericDate(time.Unix(expireAt, 0)),
			IssuedAt:  jwt.NewNumericDate(now),
			NotBefore: jwt.NewNumericDate(now),
		},
	}

	token := jwt.NewWithClaims(jwt.SigningMethodHS256, claims)
	tokenString, err := token.SignedString([]byte(secret))
	if err != nil {
		return "", 0, err
	}

	return tokenString, expireAt, nil
}
