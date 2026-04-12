package errors

import (
	"fmt"
	"net/http"
)

// Code represents an error code
type Code int

const (
	CodeSuccess           Code = 0
	CodeParamError        Code = 1001
	CodeUsernameExists    Code = 1002
	CodeLoginFailed       Code = 1003
	CodeTokenInvalid      Code = 1004
	CodeTokenExpired      Code = 1005
	CodeUserNotFound      Code = 1006
	CodeInternalError     Code = 1000
	CodeCharacterNotFound Code = 2001
	CodeConversationNotFound  Code = 3001
	CodeConversationForbidden Code = 3002
	CodeAIServiceUnavailable Code = 5001
	CodeAIServiceError       Code = 5002
)

// Error represents a business error with code and message
type Error struct {
	Code    Code
	Message string
}

func (e *Error) Error() string {
	return e.Message
}

// New creates a new Error
func New(code Code, message string) *Error {
	return &Error{Code: code, Message: message}
}

// Newf creates a new Error with formatted message
func Newf(code Code, format string, args ...interface{}) *Error {
	return &Error{Code: code, Message: fmt.Sprintf(format, args...)}
}

// Predefined errors
var (
	ErrParamError        = New(CodeParamError, "参数错误")
	ErrUsernameExists    = New(CodeUsernameExists, "用户名已存在")
	ErrLoginFailed       = New(CodeLoginFailed, "用户名或密码错误")
	ErrTokenInvalid      = New(CodeTokenInvalid, "Token无效")
	ErrTokenExpired      = New(CodeTokenExpired, "Token已过期")
	ErrUserNotFound      = New(CodeUserNotFound, "用户不存在")
	ErrInternalError     = New(CodeInternalError, "服务器内部错误")
	ErrCharacterNotFound = New(CodeCharacterNotFound, "角色不存在")
	ErrConversationNotFound  = New(CodeConversationNotFound, "会话不存在")
	ErrConversationForbidden = New(CodeConversationForbidden, "无权访问该会话")
	ErrAIServiceUnavailable = New(CodeAIServiceUnavailable, "AI 服务暂时不可用")
	ErrAIServiceError       = New(CodeAIServiceError, "AI 服务响应异常")
)

// HTTPStatus maps error code to HTTP status
func HTTPStatus(code Code) int {
	switch code {
	case CodeSuccess:
		return http.StatusOK
	case CodeParamError, CodeUsernameExists:
		return http.StatusBadRequest
	case CodeLoginFailed, CodeTokenInvalid, CodeTokenExpired:
		return http.StatusUnauthorized
	case CodeUserNotFound, CodeCharacterNotFound:
		return http.StatusNotFound
	case CodeConversationNotFound:
		return http.StatusNotFound
	case CodeConversationForbidden:
		return http.StatusForbidden
	case CodeAIServiceUnavailable, CodeAIServiceError:
		return http.StatusServiceUnavailable
	default:
		return http.StatusInternalServerError
	}
}
