package response

import (
	"net/http"

	"ai-chat/common/errors"

	"github.com/zeromicro/go-zero/rest/httpx"
)

// Response represents the standard API response format
type Response struct {
	Code    int         `json:"code"`
	Message string      `json:"message"`
	Data    interface{} `json:"data,omitempty"`
}

// Success returns a success response
func Success(data interface{}) *Response {
	return &Response{
		Code:    int(errors.CodeSuccess),
		Message: "success",
		Data:    data,
	}
}

// Error returns an error response
func Error(err error) *Response {
	if e, ok := err.(*errors.Error); ok {
		return &Response{
			Code:    int(e.Code),
			Message: e.Message,
		}
	}
	return &Response{
		Code:    int(errors.CodeInternalError),
		Message: err.Error(),
	}
}

// Write writes the response to the HTTP response writer
func Write(w http.ResponseWriter, resp interface{}, err error) {
	if err != nil {
		// 尝试获取自定义错误类型
		if e, ok := err.(*errors.Error); ok {
			httpx.WriteJson(w, errors.HTTPStatus(e.Code), Error(err))
			return
		}
		httpx.WriteJson(w, http.StatusInternalServerError, Error(err))
		return
	}
	httpx.WriteJson(w, http.StatusOK, Success(resp))
}
