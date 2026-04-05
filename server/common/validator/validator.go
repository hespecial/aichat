package validator

import (
	"reflect"
	"sync"

	"github.com/go-playground/validator/v10"
)

var (
	validate *validator.Validate
	once     sync.Once
)

// GetValidator returns the singleton validator instance
func GetValidator() *validator.Validate {
	once.Do(func() {
		validate = validator.New()
		// Use json tag name for error messages
		validate.RegisterTagNameFunc(func(fld reflect.StructField) string {
			name := fld.Tag.Get("json")
			if name == "-" {
				return ""
			}
			return name
		})
	})
	return validate
}

// Validate validates the struct and returns a formatted error message
func Validate(s interface{}) error {
	err := GetValidator().Struct(s)
	if err == nil {
		return nil
	}

	// Format the first error
	if validationErrors, ok := err.(validator.ValidationErrors); ok && len(validationErrors) > 0 {
		fe := validationErrors[0]
		switch fe.Tag() {
		case "required":
			return newFieldError(fe.Field(), "不能为空")
		case "min":
			return newFieldError(fe.Field(), "长度不能小于"+fe.Param()+"个字符")
		case "max":
			return newFieldError(fe.Field(), "长度不能超过"+fe.Param()+"个字符")
		case "email":
			return newFieldError(fe.Field(), "格式不正确")
		default:
			return newFieldError(fe.Field(), "格式不正确")
		}
	}
	return err
}

type fieldError struct {
	field   string
	message string
}

func newFieldError(field, message string) *fieldError {
	return &fieldError{field: field, message: message}
}

func (e *fieldError) Error() string {
	return e.field + e.message
}

// Field returns the field name
func (e *fieldError) Field() string {
	return e.field
}

// Message returns the error message
func (e *fieldError) Message() string {
	return e.message
}
