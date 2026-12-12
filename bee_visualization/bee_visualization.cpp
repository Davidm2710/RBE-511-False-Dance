#include <argos3/plugins/simulator/visualizations/qt-opengl/qtopengl_user_functions.h>
#include <argos3/plugins/robots/foot-bot/simulator/footbot_entity.h>
#include <argos3/core/utility/configuration/argos_configuration.h>
#include <QImage>
#include <QString>
#include <GL/gl.h>
#include <string>

using namespace argos;

class CBeeVisualization : public CQTOpenGLUserFunctions {
public:
    CBeeVisualization() {
        RegisterUserFunction<CBeeVisualization, CFootBotEntity>(&CBeeVisualization::Draw);
    }

    void Init(TConfigurationNode& node) override {
        GetNodeAttributeOrDefault(node, "image", image_, image_);
        GetNodeAttributeOrDefault(node, "size", size_, size_);
        GetNodeAttributeOrDefault(node, "height", height_, height_);
        GetNodeAttributeOrDefault(node, "rotation", rotation_, rotation_);
    }

    void Draw(CFootBotEntity&) {
        glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_CURRENT_BIT |
                     GL_TEXTURE_BIT | GL_DEPTH_BUFFER_BIT | GL_POLYGON_BIT);
        if (texture_ == 0) {
            QImage image(QString::fromStdString(image_));
            if (image.isNull()) {
                glPopAttrib();
                THROW_ARGOSEXCEPTION("Could not open bee image: " << image_);
            }
            image = image.convertToFormat(QImage::Format_RGBA8888);
            glGenTextures(1, &texture_);
            glBindTexture(GL_TEXTURE_2D, texture_);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
            glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
            glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, image.width(), image.height(),
                         0, GL_RGBA, GL_UNSIGNED_BYTE, image.constBits());
            glPopClientAttrib();
        }
        glDisable(GL_LIGHTING);
        glDisable(GL_CULL_FACE);
        glEnable(GL_TEXTURE_2D);
        glBindTexture(GL_TEXTURE_2D, texture_);
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        glEnable(GL_ALPHA_TEST);
        glAlphaFunc(GL_GREATER, 0.05f);
        glColor4f(1, 1, 1, 1);
        const Real h = size_ / 2;
        glPushMatrix();
        glTranslatef(0, 0, height_);
        glRotatef(rotation_, 0, 0, 1);
        // Texture top points toward robot-local +X.
        glBegin(GL_QUADS);
        glTexCoord2f(0, 1); glVertex3f(-h,  h, 0);
        glTexCoord2f(1, 1); glVertex3f(-h, -h, 0);
        glTexCoord2f(1, 0); glVertex3f( h, -h, 0);
        glTexCoord2f(0, 0); glVertex3f( h,  h, 0);
        glEnd();
        glPopMatrix();
        glPopAttrib();
    }
private:
    GLuint texture_ = 0;
    std::string image_ = "bee_visualization/bee.png";
    Real size_ = 0.20;
    Real height_ = 0.27;
    Real rotation_ = 0;
};

REGISTER_QTOPENGL_USER_FUNCTIONS(CBeeVisualization, "bee_visualization")
