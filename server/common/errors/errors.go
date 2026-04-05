package errors

import "fmt"

// Code 错误码类型
type Code int

const (
	CodeSuccess      Code = 0    // 成功
	CodeParamError   Code = 1001 // 参数错误
	CodeUserExists   Code = 1002 // 用户名已存在
	CodeAuthFailed   Code = 1003 // 用户名或密码错误
	CodeTokenInvalid Code = 1004 // Token 无效
	CodeTokenExpired Code = 1005 // Token 已过期
	CodeUserNotFound Code = 1006 // 用户不存在
)

// BizError 业务错误
type BizError struct {
	Code    Code
	Message string
}

func (e *BizError) Error() string {
	return fmt.Sprintf("code: %d, message: %s", e.Code, e.Message)
}

// New 创建业务错误
func New(code Code, message string) *BizError {
	return &BizError{Code: code, Message: message}
}

// NewWithCode 使用错误码创建错误（自动获取消息）
func NewWithCode(code Code) *BizError {
	return &BizError{Code: code, Message: GetMessage(code)}
}

// GetMessage 获取错误码对应的消息
func GetMessage(code Code) string {
	messages := map[Code]string{
		CodeSuccess:      "success",
		CodeParamError:   "参数错误",
		CodeUserExists:   "用户名已存在",
		CodeAuthFailed:   "用户名或密码错误",
		CodeTokenInvalid: "Token无效",
		CodeTokenExpired: "Token已过期",
		CodeUserNotFound: "用户不存在",
	}
	if msg, ok := messages[code]; ok {
		return msg
	}
	return "未知错误"
}
